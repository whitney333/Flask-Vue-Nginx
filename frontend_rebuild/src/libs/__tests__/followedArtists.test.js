import test from 'node:test'
import assert from 'node:assert/strict'
import { normalizeFollowedArtists } from '../followedArtists.js'

const ID = '65f0c0ffee65f0c0ffee65f0'
const ids = artists => normalizeFollowedArtists(artists).map(artist => artist.id)

test('gives every known shape its database id', () => {
  assert.deepEqual(ids([
    { id: ID, artist_id: '1001' },
    { artist_id: ID, english_name: 'NOVA' },
    { $oid: ID },
    { _id: { $oid: ID } },
    { _id: ID },
    { artist_objId: ID },
  ]), Array(6).fill(ID))
})

test('does not mistake the artist\'s own id for the database id', () => {
  assert.deepEqual(ids([{ artist_id: '1001' }]), [null])
})

test('keeps the other fields and handles missing lists', () => {
  assert.deepEqual(normalizeFollowedArtists([{ artist_id: ID, english_name: 'NOVA' }]),
    [{ id: ID, artist_id: ID, english_name: 'NOVA' }])
  assert.deepEqual(normalizeFollowedArtists(undefined), [])
  assert.deepEqual(normalizeFollowedArtists([null]), [])
})
