const OBJECT_ID = /^[0-9a-f]{24}$/i

// Followed artists reach the store in several shapes: { id, artist_id },
// { artist_id: <database id> } from older /user/me responses, and raw
// { $oid } references from older sign-ups. Give every entry a database `id`.
const databaseId = (artist) => {
  const id = artist?.id || artist?._id?.$oid || artist?._id || artist?.$oid || artist?.artist_objId
  if (id) return String(id)
  // artist_id is only usable when it holds the database id, not the artist's own id
  return OBJECT_ID.test(artist?.artist_id ?? '') ? artist.artist_id : null
}

export const normalizeFollowedArtists = (artists) =>
  (Array.isArray(artists) ? artists : [])
    .filter(artist => artist && typeof artist === 'object')
    .map(artist => ({ ...artist, id: databaseId(artist) }))
