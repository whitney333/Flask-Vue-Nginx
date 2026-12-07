<script setup>
import { useRoute } from 'vue-router'

defineProps({
  profile: Object,
})

const route = useRoute()
</script>

<template>
  <div>
    <v-tabs
      :model-value="route.meta.campaignTab"
      class="mb-4"
      color="indigo"
      show-arrows
    >
      <v-tab value="propose" :to="{ name: 'Campaign Posts' }">
        {{ $t('menu.campaign_propose') }}
      </v-tab>

      <v-tab value="online" :to="{ name: 'Campaign Performance' }">
        {{ $t('menu.campaign_online_performance') }}
      </v-tab>

      <v-tab value="offline" :to="{ name: 'Campaign Offline Performance' }">
        {{ $t('menu.campaign_offline_performance') }}
      </v-tab>
    </v-tabs>

    <router-view :profile="profile" />
  </div>
</template>
