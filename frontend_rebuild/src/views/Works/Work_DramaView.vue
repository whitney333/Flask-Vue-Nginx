<script setup>
    import { ref, watch } from 'vue';
    import axios from '@/axios';
    import { useArtistStore } from '@/stores/artist.js';
    import WorksDramaCard from '@/views/Works/components/Works_dramaCard.vue';

    const SKELETON_CARDS = 5

    const artistStore = useArtistStore()

    const dramas = ref([])
    const loading = ref(false)
    const loadError = ref(false)
    let latestRequest = 0

    const fetchDramas = async () => {
        const request = ++latestRequest
        const artistId = artistStore.artistId

        dramas.value = []
        loadError.value = false
        loading.value = !!artistId
        if (!artistId) return

        try {
            const resp = await axios.get(`/artist/v1/artist/${artistId}/dramas`)
            // another artist was selected while waiting
            if (request !== latestRequest) return
            dramas.value = resp.data?.data || []
        } catch (err) {
            if (request !== latestRequest) return
            console.error('fetchDramas error:', err)
            loadError.value = true
        }
        loading.value = false
    }

    watch(() => artistStore.artistId, fetchDramas, { immediate: true })
</script>

<template>
    <div class="min-h-screen w-full bg-white">
        <div class="mx-auto w-full max-w-7xl px-6 py-10">

            <!-- ===== LOADING ===== -->
            <div v-if="loading" class="drama-grid" aria-busy="true">
                <v-skeleton-loader
                    v-for="i in SKELETON_CARDS"
                    :key="i"
                    type="list-item-avatar-three-line, image"
                    class="rounded-2xl border border-gray-200"
                />
            </div>

            <!-- ===== NO ARTIST SELECTED ===== -->
            <div v-else-if="!artistStore.artistId" class="py-16 text-center text-gray-500">
                {{ $t('drama.select_artist') }}
            </div>

            <!-- ===== LOAD FAILED ===== -->
            <div v-else-if="loadError" class="flex flex-col items-center gap-4 py-16" role="alert">
                <div class="rounded-md bg-red-50 px-4 py-2 text-sm font-medium text-red-500">
                    {{ $t('drama.load_error') }}
                </div>
                <v-btn variant="tonal" color="indigo" @click="fetchDramas">
                    {{ $t('drama.retry') }}
                </v-btn>
            </div>

            <!-- ===== NO DRAMAS ===== -->
            <div v-else-if="!dramas.length" class="flex flex-col items-center gap-3 py-16 text-gray-500">
                <v-icon icon="mdi-television-classic" size="48" class="text-gray-300" aria-hidden="true" />
                {{ $t('drama.empty') }}
            </div>

            <!-- ===== DRAMAS ===== -->
            <div v-else class="drama-grid">
                <WorksDramaCard v-for="drama in dramas" :key="drama.id" :drama="drama" />
            </div>

        </div>
    </div>
</template>

<style scoped>
    .drama-grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(min(100%, 280px), 1fr));
        gap: 1rem;
    }
</style>
