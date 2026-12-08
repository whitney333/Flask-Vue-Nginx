<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useDisplay } from 'vuetify'

defineProps({
  profile: Object,
})

const route = useRoute()
const router = useRouter()
const { mdAndUp } = useDisplay()

const isCampaign = computed(() =>
  route.matched.some((record) => record.name === 'Campaign')
)

const hasOfflineRoute = router.hasRoute('Campaign Offline Performance')

const campaignTabsByRoute = {
  'Campaign Posts': 'propose',
  'Campaign Create Posts': 'propose',
  'Campaign Performance': 'online',
  'Campaign Offline Performance': 'offline',
  'Campaign Offline Event Detail': 'offline',
}

const activeCampaignTab = computed(() =>
  route.meta.campaignTab ?? campaignTabsByRoute[route.name]
)
</script>

<template>
  <div>
    <div
      v-if="isCampaign"
      class="mb-4"
      :class="{ 'campaign-tabs--sticky': !mdAndUp }"
    >
      <v-tabs
        :model-value="activeCampaignTab"
        :aria-label="$t('menu.campaign')"
        color="indigo"
        show-arrows
      >
        <v-tab value="propose" :to="{ name: 'Campaign Posts' }">
          {{ $t('menu.campaign_propose') }}
        </v-tab>
        <v-tab value="online" :to="{ name: 'Campaign Performance' }">
          {{ $t('menu.campaign_online_performance') }}
        </v-tab>
        <v-tab
          v-if="hasOfflineRoute"
          value="offline"
          :to="{ name: 'Campaign Offline Performance' }"
        >
          {{ $t('menu.campaign_offline_performance') }}
        </v-tab>
      </v-tabs>
    </div>

    <router-view :profile="profile" />
  </div>
</template>

<style scoped>
.campaign-tabs--sticky {
  position: sticky;
  inset-block-start: var(--v-layout-top, 0px);
  z-index: 2;
  background-color: rgb(var(--v-theme-surface));
}
</style>
