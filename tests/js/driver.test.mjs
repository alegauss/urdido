import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { storyClock, takeLength } from '../../js/recording/clock.mjs';
import { storyMoves } from '../../js/recording/moves.mjs';
import * as legacy from '../../js/story-moves.mjs';

// A page and a locator that only keep what was asked of them.
const fakePage = () => {
	const calls = [];
	return {
		calls,
		addInitScript: async ( fn, arg ) => calls.push( [ 'init', fn.name, arg ] ),
		waitForTimeout: async ( ms ) => calls.push( [ 'wait', ms ] ),
		evaluate: async () => calls.push( [ 'evaluate' ] ),
		mouse: { move: async ( x, y ) => calls.push( [ 'move', x, y ] ) },
	};
};
const fakeLocator = ( calls, box = { x: 100, y: 200, width: 40, height: 20 } ) => ( {
	boundingBox: async () => box,
	waitFor: async () => calls.push( [ 'waitFor' ] ),
	evaluate: async () => calls.push( [ 'glide' ] ),
	click: async () => calls.push( [ 'click' ] ),
	fill: async ( text ) => calls.push( [ 'fill', text ] ),
	pressSequentially: async ( text, { delay } ) => calls.push( [ 'press', text, delay ] ),
} );
// A clock that moves only when told to.
const ticking = () => {
	let ms = 1000;
	return { now: () => ms, add: ( s ) => { ms += s * 1000; } };
};

test( 'UR15: not recording, the moves are plain steps and nothing is drawn', async () => {
	const page = fakePage();
	const moves = await storyMoves( page, { record: false } );
	const field = fakeLocator( page.calls );
	await moves.click( field );
	await moves.type( field, 'tent' );
	await moves.glide( field );
	await moves.rest();
	assert.deepEqual( page.calls, [ [ 'click' ], [ 'fill', 'tent' ] ] );
} );

test( 'UR15: recording, the pointer is drawn and reaches the control before the click', async () => {
	const page = fakePage();
	const marks = [];
	const moves = await storyMoves( page, { mark: ( box ) => marks.push( box ) } );
	await moves.click( fakeLocator( page.calls ) );
	assert.deepEqual( page.calls[ 0 ], [ 'init', 'pointer', undefined ] );
	const kinds = page.calls.map( ( [ kind ] ) => kind );
	assert.ok( kinds.indexOf( 'move' ) < kinds.indexOf( 'click' ) );
	assert.deepEqual( page.calls.find( ( [ k ] ) => 'move' === k ), [ 'move', 120, 210 ] );
	assert.deepEqual( marks, [ { x: 100, y: 200, width: 40, height: 20 } ] );
} );

test( 'UR15: the story-moves name still imports the one driver', () => {
	assert.equal( legacy.storyMoves, storyMoves );
} );

test( 'UR15: a chapter keeps its line, focus, skip and result, in the shape a video cuts by', async () => {
	const page = fakePage();
	const time = ticking();
	const clock = storyClock( page, {
		takeLength: ( name ) => ( 'chapter-1' === name ? 3 : 2 ),
		clock: time.now,
	} );
	const moves = await storyMoves( page, { mark: clock.mark } );
	await clock.chapter( '1. Arrives', async () => {
		time.add( 1 );
		const line = clock.speak( 'chapter-1' );
		assert.equal( line, 1 + 3 + 0.4 );
		await moves.click( fakeLocator( page.calls ) );
		await clock.skipping( async () => time.add( 2 ) );
		clock.release();
		const telling = clock.tell( 'chapter-1-result' );
		time.add( 0.5 );
		await clock.until( telling );
		await clock.highlight();
	} );
	const [ entry ] = clock.chapters;
	assert.deepEqual( Object.keys( entry ), [ 'title', 'start', 'highlight', 'voice', 'focus', 'skip', 'result', 'end' ] );
	assert.deepEqual( entry.voice, { name: 'chapter-1', at: 1 } );
	assert.deepEqual( entry.focus, [ { at: 1, box: { x: 100, y: 200, width: 40, height: 20 } }, { at: 3 } ] );
	assert.deepEqual( entry.skip, [ { from: 1, to: 3 } ] );
	assert.deepEqual( entry.result, { name: 'chapter-1-result', at: 3 } );
	// until() waits what is left of the told line: 3 + 2 + 0.4 - 3.5 s.
	assert.ok( page.calls.some( ( [ k, ms ] ) => 'wait' === k && Math.abs( ms - 1900 ) < 1e-6 ) );
} );

test( 'UR15: not recording, a chapter waits for nothing and chapters.json says so', async () => {
	const page = fakePage();
	const clock = storyClock( page, { record: false, takeLength: () => 9, clock: ticking().now } );
	await clock.chapter( '1. Arrives', async () => {
		assert.equal( clock.speak( 'chapter-1' ), clock.now() );
		await clock.focus( fakeLocator( page.calls ) );
		await clock.type( fakeLocator( page.calls ), 'a tent' );
		await clock.linger();
	} );
	assert.ok( ! page.calls.some( ( [ k ] ) => 'wait' === k ) );
	const out = mkdtempSync( join( tmpdir(), 'urdido-clock-' ) );
	const file = clock.write( out, { language: 'en' } );
	const written = readFileSync( file, 'utf8' );
	const read = JSON.parse( written );
	assert.deepEqual( Object.keys( read ), [ 'record', 'language', 'chapters' ] );
	assert.equal( read.record, false );
	assert.deepEqual( Object.keys( read.chapters[ 0 ] ), [ 'title', 'start', 'highlight', 'voice', 'end' ] );
	assert.equal( written, JSON.stringify( read, null, 2 ) );
} );

test( 'UR15: a chapter runs inside the step it is given', async () => {
	const titles = [];
	const clock = storyClock( fakePage(), {
		record: false,
		step: ( title, run ) => { titles.push( title ); return run(); },
	} );
	await clock.chapter( '2. Says what she needs', async () => {} );
	assert.deepEqual( titles, [ '2. Says what she needs' ] );
} );

test( 'UR15: a take that no longer speaks its line runs 0 s', () => {
	const narration = {
		takeFile: () => 'never-read.mp3',
		lines: () => [ [ 'chapter-1', { en: 'Hello' } ] ],
		current: () => false,
	};
	assert.equal( takeLength( narration, 'en', 'chapter-1' ), 0 );
} );
