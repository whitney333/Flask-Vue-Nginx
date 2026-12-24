<script setup>
    import { computed } from 'vue';
    import SNSCard from '@/views/SNS/components/SNS_card.vue'
    import rednoteJSON from './json/rednoteViewDetails.json'
    import iconSrc from '@/assets/icons/xiaohongshu.svg'
    import { useArtistStore } from "@/stores/artist.js";
    import { useUserStore } from "@/stores/user.js";

    const artistStore = useArtistStore()
    const userStore = useUserStore()

    const colors = ["#FF2442", "#FF2442"]
    const hasRednote = computed(() => {
      return !!artistStore.artist?.rednote_id
    })

    // date value
    const today = new Date().toISOString().slice(0, 10)
    const cardValueLists = computed(() => {
      // if rednote_id not exists, do not render the chart
      if (!hasRednote.value) return []
      if (userStore.isPremium === undefined) return []

      const range = userStore.hasActivePremium ? "365d" : "28d"

      const keys = [
        rednoteJSON.rednoteFollowerValue,
        rednoteJSON.rednoteFollowingValue,
      ]
      return keys.map((base) => ({
          ...base,
          fetchURL: `${base.fetchURL}?date_end=${today}&range=${range}&artist_id=${artistStore.artistId}`,
      }))
    })
</script>

<template>
  <!-- ===== Full width background ===== -->
  <div class="w-full min-h-screen bg-white">

    <!-- ===== Content wrapper ===== -->
    <div class="mx-auto w-full max-w-7xl px-6 pt-10 pb-0">

      <!-- ===== LOADING ===== -->
      <div v-if="artistStore.loading" class="flex justify-center">
        <v-progress-circular indeterminate color="grey" />
      </div>

      <!-- ===== LOAD FAILED ===== -->
      <div v-else-if="artistStore.loadError && !hasRednote" class="flex justify-center">
        <div class="bg-red-50 text-red-500 px-4 py-2 rounded-md text-sm font-medium">
          {{ $t('Unable to load artist information. Please try again.') }}
        </div>
      </div>

      <!-- ===== NO REDNOTE ACCOUNT ===== -->
      <div
        v-else-if="!hasRednote"
        class="flex justify-center"
      >
        <div class="flex items-center bg-red-50 text-red-500 px-4 py-2 rounded-md">
          <svg class="w-5 h-5 mr-2 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
            <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-11H9v4h2V7zm0 6H9v2h2v-2z"
                  clip-rule="evenodd"/>
          </svg>
          <span class="text-sm font-medium">
            {{ $t('This artist does not have a Rednote account.') }}
          </span>
        </div>
      </div>

      <!-- ===== HAS REDNOTE ===== -->
      <template v-else>

        <!-- cards -->
        <div class="mb-10">
          <div class="flex flex-wrap justify-center gap-4">
            <SNSCard
              v-for="card in cardValueLists"
              :key="card.chart"
              :iconSrc="iconSrc"
              :colors="colors"
              :value="card"
            />
          </div>
        </div>

      </template>

    </div>
  </div>
</template>
