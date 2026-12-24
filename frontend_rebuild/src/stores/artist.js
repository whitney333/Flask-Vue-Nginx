// stores/artist.js
import {defineStore} from 'pinia'
import {ref} from 'vue'
import axios from '@/axios'
import {getAuth} from 'firebase/auth'

export const useArtistStore = defineStore('artist', () => {
    const artistId = ref(null)
    const artist = ref({
        id: null,
        threads: null,
        instagram_id: null,
        instagram_user: null,
        youtube_id: null,
        tiktok_id: null,
        bilibili_id: null,
        weibo_id: null,
        rednote_id: null,
        spotify_id: null,
        melon_id: null,
        genie_id: null,
        apple_id: null,
    })

    // not persisted: state of the latest setArtistId request
    const loading = ref(false)
    const loadError = ref(false)
    let latestRequest = 0

    // fetch artist info by ID, throws if the request fails
    async function fetchArtistInfo(id) {
        if (!id) return null
        const resp = await axios.get(`/artist/info?artist_id=${id}`)
        const data = resp.data?.data?.[0] || null
        if (!data) return null

        return {
            id: data._id || null,
            threads: data.threads || null,
            instagram_id: data.instagram_id || null,
            instagram_user: data.instagram_user || null,
            youtube_id: data.youtube_id || null,
            tiktok_id: data.tiktok_id || null,
            bilibili_id: data.bilibili_id || null,
            weibo_id: data.weibo_id || null,
            rednote_id: data.rednote_id || null,
            spotify_id: data.spotify_id || null,
            melon_id: data.melon_id || null,
            genie_id: data.genie_id || null,
            apple_id: data.apple_id || null,
        }
    }

    async function setArtistId(id) {
        const request = ++latestRequest
        const isSameArtist = artist.value?.id === id
        artistId.value = id
        loadError.value = false
        loading.value = !!id

        if (!id) {
            artist.value = {
                id: null,
                threads: null,
                instagram_id: null,
                instagram_user: null,
                youtube_id: null,
                tiktok_id: null,
                bilibili_id: null,
                weibo_id: null,
                rednote_id: null,
                spotify_id: null,
                melon_id: null,
                genie_id: null,
                apple_id: null,
            }
            return
        }

        let info = null
        let failed = false
        try {
            info = await fetchArtistInfo(id)
        } catch (err) {
            console.error('fetchArtistInfo error:', err)
            failed = true
        }

        // another artist was selected (or the store was reset) while waiting
        if (request !== latestRequest) return

        loading.value = false
        loadError.value = failed
        // a failed refresh keeps the info already loaded for this artist
        if (failed && isSameArtist) return

        artist.value = info || {
            id: null,
            threads: null,
            instagram_id: null,
            instagram_user: null,
            youtube_id: null,
            tiktok_id: null,
            bilibili_id: null,
            weibo_id: null,
            rednote_id: null,
            spotify_id: null,
            melon_id: null,
            genie_id: null,
            apple_id: null,
        }
    }

    function reset() {
        latestRequest++
        loading.value = false
        loadError.value = false
        artistId.value = null
        artist.value = {
            id: null,
            threads: null,
            instagram_id: null,
            instagram_user: null,
            youtube_id: null,
            tiktok_id: null,
            bilibili_id: null,
            weibo_id: null,
            rednote_id: null,
            spotify_id: null,
            melon_id: null,
            genie_id: null,
            apple_id: null,
        }
    }

    return {
        artistId,
        artist,
        loading,
        loadError,
        setArtistId,
        fetchArtistInfo,
        reset
    }
}, {persist: {pick: ['artistId', 'artist']}},)
