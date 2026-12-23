<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useDisplay } from 'vuetify'
import axios from '@/axios'
import CampaignPercentCard from '@/views/Campaign/components/Campaign_PercentCard.vue'
import CampaignDataTable from '@/views/Campaign/components/Campaign_DataTable.vue'
import CampaignColumnCard from '@/views/Campaign/components/Campaign_ColumnCard.vue'
import Campaign_RegionFlag from '@/views/Campaign/components/Campaign_RegionFlag.vue'
import { exportWorkbook } from '@/libs/xlsx-export.js'
import campaignJSON from './json/campaignViewDetails.json'

const { t, locale } = useI18n({ useScope: 'global' })
const { smAndDown } = useDisplay()
const createRoute = '/campaign/posts/create'

const campaigns = ref([])
const listLoading = ref(true)
const listError = ref(false)
const query = ref('')
const selectedType = ref('all')
const selectedStatus = ref('all')

const selectedCampaign = ref(null)
const detailsOpen = ref(false)
const cancelTarget = ref(null)
const cancelOpen = ref(false)
const cancelling = ref(false)
const cancelError = ref('')
const notification = ref('')
const notificationOpen = ref(false)

const performanceCampaign = ref(null)
const performanceOpen = ref(false)
const performanceLoading = ref(false)
const performanceError = ref(false)
const performanceData = ref(null)
const exportError = ref(false)
const exporting = ref(false)
let listRequest
let performanceRequest
let detailsTrigger
let performanceTrigger

const statusInfo = {
  submitted: { label: 'Submitted', color: 'indigo' },
  approved: { label: 'Approved', color: 'green-darken-2' },
  cancelled: { label: 'Cancelled', color: 'grey-darken-2' },
}
const typeOptions = computed(() => [
  { value: 'all', label: t('campaign.all_proposals', 'All') },
  { value: 'online', label: t('campaign.type_online', 'Online') },
  { value: 'offline', label: t('campaign.type_offline', 'Offline') },
])
const statusOptions = computed(() => [
  { value: 'all', title: t('campaign.all_statuses', 'All statuses') },
  ...Object.entries(statusInfo).map(([value, { label }]) => ({ value, title: t(`campaign.${value}`, label) })),
])

const displayLocale = computed(() => ({ en: 'en-US', tw: 'zh-TW', hk: 'zh-HK', cn: 'zh-CN', kr: 'ko-KR' }[locale.value] ?? locale.value))
const dateFormat = computed(() => new Intl.DateTimeFormat(displayLocale.value, { year: 'numeric', month: 'short', day: 'numeric' }))
const monthFormat = computed(() => new Intl.DateTimeFormat(displayLocale.value, { year: 'numeric', month: 'short', timeZone: 'UTC' }))
const numberFormat = computed(() => new Intl.NumberFormat(displayLocale.value))
const formatDate = (value) => {
  if (!value) return ''
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? '' : dateFormat.value.format(date)
}
const formatNumber = (value) =>
  typeof value === 'number' && Number.isFinite(value) ? numberFormat.value.format(value) : '—'
const asArray = (value) => Array.isArray(value) ? value : []

const campaignType = (campaign) => campaign.proposal_type === 'offline' ? 'offline' : 'online'
const typeLabel = (campaign) => t(`campaign.type_${campaignType(campaign)}`, campaignType(campaign) === 'offline' ? 'Offline' : 'Online')
const statusLabel = (status) => statusInfo[status]
  ? t(`campaign.${status}`, statusInfo[status].label)
  : t('campaign.unknown_status', 'Unknown status')
const statusColor = (status) => statusInfo[status]?.color ?? 'grey-darken-2'
const englishArtistName = (campaign) => campaign.artist_en_name?.trim() || ''
const koreanArtistName = (campaign) => campaign.artist_kr_name?.trim() || ''
const artistName = (campaign) => {
  const english = englishArtistName(campaign)
  const korean = koreanArtistName(campaign)
  if (english && korean && english !== korean) return `${english} (${korean})`
  return english || korean
}
const titleFor = (campaign) => {
  if (campaignType(campaign) === 'offline') {
    return artistName(campaign) || t('campaign.offline_event', 'Offline event')
  }
  return campaign.info?.title?.trim() || t('campaign.online_campaign', 'Online campaign')
}
const onlineArtistCaption = (campaign) => campaignType(campaign) === 'online' ? artistName(campaign) : ''

const translateValue = (namespace, name) => t(`${namespace}.${name.toLowerCase().replace(/\s+/g, '_')}`, name)
const regionName = (name) => name === 'China' ? 'Mainland China' : name
const regionsFor = (campaign) => [...new Set(asArray(campaign.region).filter(Boolean).map(regionName))]
const platformNames = (campaign) => asArray(campaign.platform).filter(Boolean).map((name) => translateValue('sns', name))
const monthNames = (campaign) => asArray(campaign.offline_details?.availability_months)
  .map((month) => String(month).slice(0, 7))
  .filter((month) => /^\d{4}-(0[1-9]|1[0-2])$/.test(month))
  .map((month) => monthFormat.value.format(new Date(`${month}-01T00:00:00Z`)))
const detailMonths = computed(() => selectedCampaign.value ? monthNames(selectedCampaign.value) : [])

const safeLink = (value) => {
  if (!value) return ''
  try {
    const url = new URL(value)
    return ['http:', 'https:'].includes(url.protocol) ? url.href : ''
  } catch {
    return ''
  }
}

const filtersActive = computed(() => Boolean(query.value?.trim() || selectedType.value !== 'all' || selectedStatus.value !== 'all'))
const visibleCampaigns = computed(() => {
  const search = query.value?.trim().toLowerCase() || ''
  return campaigns.value.filter((campaign) =>
    (selectedType.value === 'all' || campaignType(campaign) === selectedType.value)
    && (selectedStatus.value === 'all' || campaign.status === selectedStatus.value)
    && (!search || [campaign.campaign_id, campaign.artist_en_name, campaign.artist_kr_name, campaign.info?.title]
      .some((value) => String(value ?? '').toLowerCase().includes(search))),
  )
})
const clearFilters = () => {
  query.value = ''
  selectedType.value = 'all'
  selectedStatus.value = 'all'
}

const loadCampaigns = async () => {
  listRequest?.abort()
  const request = new AbortController()
  listRequest = request
  listLoading.value = true
  listError.value = false
  try {
    const response = await axios.get('/campaign/v1/read', { signal: request.signal })
    const records = response.data?.data
    if (!Array.isArray(records)) throw new Error('Expected a campaign list')
    if (!request.signal.aborted) campaigns.value = records
  } catch {
    if (!request.signal.aborted) listError.value = true
  } finally {
    if (!request.signal.aborted) listLoading.value = false
  }
}

const openDetails = (campaign, event) => {
  detailsTrigger = event?.currentTarget
  selectedCampaign.value = campaign
  detailsOpen.value = true
}

const openCancel = (campaign) => {
  if (campaign.status !== 'submitted') return
  cancelTarget.value = campaign
  cancelError.value = ''
  cancelOpen.value = true
}

const confirmCancel = async () => {
  if (!cancelTarget.value || cancelling.value || cancelTarget.value.status !== 'submitted') return
  const campaign = cancelTarget.value
  cancelling.value = true
  cancelError.value = ''
  try {
    await axios.patch(`/campaign/v1/cancel/${campaign.campaign_id}`, { status: 'cancelled' })
    campaign.status = 'cancelled'
    const listed = campaigns.value.find((item) => item.campaign_id === campaign.campaign_id)
    if (listed) listed.status = 'cancelled'
    cancelOpen.value = false
    notification.value = t('campaign.cancel_success', 'Campaign cancelled successfully.')
    notificationOpen.value = true
  } catch (error) {
    if (error.response?.status === 409) {
      cancelError.value = t('campaign.cancel_conflict', 'The proposal status changed. Close this dialog to view the latest status.')
      await loadCampaigns()
      cancelTarget.value = campaigns.value.find((item) => item.campaign_id === campaign.campaign_id) ?? null
    } else {
      cancelError.value = t('campaign.cancel_error', 'Could not cancel the proposal. Please try again.')
    }
  } finally {
    cancelling.value = false
  }
}

const canSeePerformance = (campaign) => campaignType(campaign) === 'online' && campaign.status === 'approved'
const campaignDetail = computed(() => asArray(performanceData.value?.post))
const campaignChartCountryData = computed(() => asArray(performanceData.value?.total_country))
const campaignChartRegionData = computed(() => asArray(performanceData.value?.total_region))
const campaignChartPlatformData = computed(() => asArray(performanceData.value?.total_platform))
const hasPerformanceData = computed(() =>
  campaignDetail.value.length || campaignChartCountryData.value.length
  || campaignChartRegionData.value.length || campaignChartPlatformData.value.length,
)

const loadPerformance = async () => {
  const campaign = performanceCampaign.value
  if (!campaign) return
  performanceRequest?.abort()
  const request = new AbortController()
  performanceRequest = request
  performanceLoading.value = true
  performanceData.value = null
  performanceError.value = false
  exportError.value = false

  try {
    const response = await axios.get(`/campaign/v1/detail/${campaign.campaign_id}`, { signal: request.signal })
    const report = response.data?.data
    if (!report || typeof report !== 'object' || Array.isArray(report)) throw new Error('Expected a performance report')
    if (!request.signal.aborted) performanceData.value = report
  } catch {
    if (!request.signal.aborted) performanceError.value = true
  } finally {
    if (!request.signal.aborted) performanceLoading.value = false
  }
}

const openPerformance = (campaign, event) => {
  if (!canSeePerformance(campaign)) return
  performanceTrigger = detailsOpen.value ? detailsTrigger : event?.currentTarget
  detailsOpen.value = false
  performanceCampaign.value = campaign
  performanceOpen.value = true
  loadPerformance()
}

const setPerformanceOpen = (open) => {
  performanceOpen.value = open
  if (!open) performanceRequest?.abort()
}

const restoreDetailsFocus = () => {
  if (!performanceOpen.value && detailsTrigger?.isConnected) detailsTrigger.focus()
}
const restorePerformanceFocus = () => {
  if (performanceTrigger?.isConnected) performanceTrigger.focus()
}

onMounted(loadCampaigns)
onBeforeUnmount(() => {
  listRequest?.abort()
  performanceRequest?.abort()
})

const parseEngagement = (value) => {
  if (!value) return 0
  return Number(String(value).replace('%', '')) || 0
}

const calculateSummary = (posts) => {
  if (!posts.length) {
    return {
      total_reach: 0,
      total_reaction: 0,
      total_cost: 0,
      avg_engagement: '0.00%',
      weighted_avg_engagement: '0.00%',
      cpr: 0,
      cpe: 0
    }
  }

  let totalReach = 0
  let totalReaction = 0
  let totalCost = 0
  let engagementSum = 0
  let weightedEngagementSum = 0

  posts.forEach(p => {
    const reach = Number(p.reach) || 0
    const reaction = Number(p.reaction) || 0
    const cost = Number(p.cost) || 0
    const engagement = parseEngagement(p.engagement)

    totalReach += reach
    totalReaction += reaction
    totalCost += cost

    engagementSum += engagement
    weightedEngagementSum += engagement * reach
  })

  const avgEngagement = engagementSum / posts.length
  const weightedAvgEngagement =
      totalReach > 0
          ? weightedEngagementSum / totalReach
          : 0

  const cpr = totalReach > 0 ? totalCost / totalReach : 0
  const cpe = totalReaction > 0 ? totalCost / totalReaction : 0

  return {
    total_reach: totalReach,
    total_reaction: totalReaction,
    total_cost: totalCost,
    avg_engagement: `${avgEngagement.toFixed(2)}%`,
    weighted_avg_engagement: `${weightedAvgEngagement.toFixed(2)}%`,
    cpr: cpr.toFixed(4),
    cpe: cpe.toFixed(4)
  }
}

const exportDialogData = async () => {
  const campaign = performanceData.value
  if (!campaign || exporting.value) return

  const posts = campaignDetail.value
  const summary = calculateSummary(posts)

  /* =========================
   * Sheet 1：Summary
   * ========================= */
  const summarySheetData = [
    {
      campaign_id: campaign.campaign_id,
      artist_en_name: campaign.artist_en_name,
      artist_kr_name: campaign.artist_kr_name,
      total_reach: summary.total_reach,
      total_reaction: summary.total_reaction,
      total_cost: summary.total_cost,
      avg_engagement: summary.avg_engagement,
      weighted_avg_engagement: summary.weighted_avg_engagement,
      cpr: summary.cpr,
      cpe: summary.cpe
    },
    // break line
    {},
    // ===== Total region =====
    {section: "Total Region"},
    ...campaignChartRegionData.value.map(c => ({
      name: c.name,
      count: c.count
    })),
    // break line
    {},
    // ===== Total country =====
    {section: "Total Country"},
    ...campaignChartCountryData.value.map(c => ({
      name: c.name,
      count: c.count
    })),
    // break line
    {},
    // ===== Total platform =====
    {section: "Total Platform"},
    ...campaignChartPlatformData.value.map(p => ({
      name: p.name,
      count: p.count
    }))
  ]

  /* =========================
   * Sheet 2：POSTS
   * ========================= */
  const postSheetData = posts.map(post => {
    const reach = Number(post.reach) || 0
    const reaction = Number(post.reaction) || 0
    const cost = Number(post.cost) || 0

    return {
      campaign_id: campaign.campaign_id,
      artist_en_name: campaign.artist_en_name,
      artist_kr_name: campaign.artist_kr_name,
      post_platform: post.platform,
      kol_account: post.kol_account,
      target_country: post.target_country,
      post_type: post.type,
      post_created_at: post.post_created_at,

      reach: reach,
      reaction: reaction,
      engagement: post.engagement,

      latest_view: post.latest_view,
      one_hour_view: post.one_hour_view,
      twentyfour_hour_view: post.twentyfour_hour_view,

      cost: cost,
      cost_per_view: post.cost_per_view,
      cost_per_reach: post.cost_per_reach,


      post_url: post.url,
      used_hashtag: post.used_hashtag?.join(' | ')
    }
  })

  exporting.value = true
  exportError.value = false
  try {
    await exportWorkbook(
        [
          { name: 'Summary', rows: summarySheetData },
          { name: 'Posts', rows: postSheetData }
        ],
        `Campaign_${campaign.campaign_id}_SummaryReport.xlsx`
    )
  } catch {
    if (performanceData.value === campaign) exportError.value = true
  } finally {
    exporting.value = false
  }
}
</script>

<template>
  <section class="proposals-page" aria-labelledby="campaign-proposals-title">
    <header class="page-heading">
      <h1 id="campaign-proposals-title">{{ t('campaign.my_proposals', 'My Proposals') }}</h1>
      <v-btn
        v-if="listLoading || listError || campaigns.length"
        :to="createRoute"
        color="indigo-darken-2"
        prepend-icon="mdi-plus"
        class="text-none"
      >
        {{ t('campaign.new_proposal', 'New Proposal') }}
      </v-btn>
    </header>

    <div class="list-panel">
      <div v-if="campaigns.length" class="proposal-toolbar">
        <v-btn-toggle
          v-model="selectedType"
          mandatory
          divided
          density="compact"
          variant="text"
          :aria-label="t('campaign.proposal_type', 'Proposal type')"
          class="proposal-types"
        >
          <v-btn v-for="option in typeOptions" :key="option.value" :value="option.value" class="text-none">
            {{ option.label }}
          </v-btn>
        </v-btn-toggle>

        <v-text-field
          v-model="query"
          :label="t('campaign.search_proposals', 'Search proposals')"
          prepend-inner-icon="mdi-magnify"
          variant="outlined"
          density="compact"
          clearable
          hide-details
          class="proposal-search proposal-filter"
        />
        <v-select
          v-model="selectedStatus"
          :items="statusOptions"
          :label="t('campaign.status', 'Status')"
          variant="outlined"
          density="compact"
          hide-details
          class="proposal-filter"
        />
      </div>

      <div v-if="listLoading" class="list-placeholder" role="status" :aria-label="t('campaign.loading_campaign', 'Loading campaign data')">
        <v-skeleton-loader v-for="row in 3" :key="row" type="list-item-two-line" />
      </div>
      <div v-else-if="listError" class="list-state">
        <v-alert type="error" variant="tonal">
          {{ t('campaign.proposals_load_error', 'Could not load your proposals.') }}
        </v-alert>
        <v-btn variant="outlined" class="text-none" @click="loadCampaigns">
          {{ t('common.retry', 'Retry') }}
        </v-btn>
      </div>
      <div v-else-if="!campaigns.length" class="list-state empty-state">
        <span class="empty-state-icon" aria-hidden="true">
          <v-icon icon="mdi-clipboard-text-outline" size="28" />
        </span>
        <h2>{{ t('campaign.no_campaigns', 'No campaigns yet') }}</h2>
        <p>{{ t('campaign.no_campaigns_hint', 'Start by creating your first campaign.') }}</p>
        <v-btn :to="createRoute" color="indigo-darken-2" prepend-icon="mdi-plus" class="text-none">
          {{ t('campaign.new_proposal', 'New Proposal') }}
        </v-btn>
      </div>
      <div v-else-if="!visibleCampaigns.length" class="list-state empty-state">
        <h2>{{ t('campaign.no_matching_proposals', 'No matching proposals') }}</h2>
        <v-btn v-if="filtersActive" variant="outlined" class="text-none" @click="clearFilters">
          {{ t('common.clear_filters', 'Clear filters') }}
        </v-btn>
      </div>
      <ul v-else class="proposal-list">
        <li v-for="campaign in visibleCampaigns" :key="campaign.campaign_id" class="proposal-row">
          <div class="proposal-identity">
            <div class="proposal-badges">
              <v-chip size="small" variant="flat" class="proposal-type-chip">{{ typeLabel(campaign) }}</v-chip>
              <v-chip size="small" variant="tonal" :color="statusColor(campaign.status)">{{ statusLabel(campaign.status) }}</v-chip>
            </div>
            <div class="proposal-name">
              <v-avatar class="artist-thumbnail" size="44" aria-hidden="true">
                <v-img v-if="campaign.artist_image_url" :src="campaign.artist_image_url" alt="" cover>
                  <template #error><v-icon icon="mdi-account-outline" /></template>
                </v-img>
                <v-icon v-else icon="mdi-account-outline" />
              </v-avatar>
              <div>
                <h2>{{ titleFor(campaign) }}</h2>
                <p v-if="onlineArtistCaption(campaign)" class="artist-name">{{ onlineArtistCaption(campaign) }}</p>
                <p class="proposal-meta">
                  <span v-if="formatDate(campaign.created_at)">{{ formatDate(campaign.created_at) }}</span>
                  <span>#{{ campaign.campaign_id }}</span>
                </p>
              </div>
            </div>
          </div>

          <dl class="proposal-facts">
            <div>
              <dt>{{ t('campaign.regions', 'Regions') }}</dt>
              <dd v-if="regionsFor(campaign).length" class="region-list">
                <span v-for="region in regionsFor(campaign).slice(0, 2)" :key="region">
                  <Campaign_RegionFlag :country="region" />
                  {{ translateValue('country', region) }}
                </span>
                <span v-if="regionsFor(campaign).length > 2" class="more-regions">
                  +{{ regionsFor(campaign).length - 2 }}
                </span>
              </dd>
              <dd v-else>—</dd>
            </div>
            <div v-if="campaignType(campaign) === 'offline'">
              <dt>{{ t('campaign.availability_months', 'Available months') }}</dt>
              <dd>{{ monthNames(campaign).slice(0, 2).join(' · ') || '—' }}<span v-if="monthNames(campaign).length > 2"> +{{ monthNames(campaign).length - 2 }}</span></dd>
            </div>
            <div v-else>
              <dt>{{ t('campaign.platforms', 'Platforms') }}</dt>
              <dd>{{ platformNames(campaign).join(' · ') || '—' }}</dd>
            </div>
          </dl>

          <div class="proposal-actions">
            <v-btn variant="outlined" class="proposal-details-action text-none" @click="openDetails(campaign, $event)">
              {{ t('campaign.view_details', 'View details') }}
            </v-btn>
            <v-menu v-if="campaign.status === 'submitted'" location="bottom end">
              <template #activator="{ props }">
                <v-btn
                  v-bind="props"
                  variant="text"
                  icon="mdi-dots-horizontal"
                  class="proposal-menu-action"
                  :aria-label="t('campaign.proposal_actions_for', { title: titleFor(campaign) }, 'Actions for {title}')"
                />
              </template>
              <v-list density="compact">
                <v-list-item prepend-icon="mdi-close-circle-outline" @click="openCancel(campaign)">
                  <v-list-item-title>{{ t('campaign.cancel_proposal', 'Cancel proposal') }}</v-list-item-title>
                </v-list-item>
              </v-list>
            </v-menu>
            <v-btn
              v-if="canSeePerformance(campaign)"
              variant="text"
              prepend-icon="mdi-chart-line"
              class="proposal-performance-action text-none"
              @click="openPerformance(campaign, $event)"
            >
              {{ t('campaign.view_performance', 'View performance') }}
            </v-btn>
          </div>
        </li>
      </ul>
    </div>

    <v-dialog
      v-model="detailsOpen"
      :fullscreen="smAndDown"
      :max-width="smAndDown ? undefined : 600"
      width="100%"
      scrollable
      content-class="campaign-proposal-detail campaign-proposal-scroll-content"
      aria-labelledby="proposal-detail-title"
      @after-leave="restoreDetailsFocus"
    >
      <v-card v-if="selectedCampaign" class="detail-card">
        <header class="dialog-heading">
          <div>
            <div class="proposal-badges">
              <v-chip size="small" variant="flat" class="proposal-type-chip">{{ typeLabel(selectedCampaign) }}</v-chip>
              <v-chip size="small" variant="tonal" :color="statusColor(selectedCampaign.status)">{{ statusLabel(selectedCampaign.status) }}</v-chip>
            </div>
            <div class="proposal-name">
              <v-avatar class="artist-thumbnail" size="44" aria-hidden="true">
                <v-img v-if="selectedCampaign.artist_image_url" :src="selectedCampaign.artist_image_url" alt="" cover>
                  <template #error><v-icon icon="mdi-account-outline" /></template>
                </v-img>
                <v-icon v-else icon="mdi-account-outline" />
              </v-avatar>
              <div>
                <h2 id="proposal-detail-title">{{ titleFor(selectedCampaign) }}</h2>
                <p v-if="onlineArtistCaption(selectedCampaign)" class="artist-name">{{ onlineArtistCaption(selectedCampaign) }}</p>
              </div>
            </div>
          </div>
          <v-btn icon="mdi-close" variant="text" :aria-label="t('campaign.close', 'Close')" @click="detailsOpen = false" />
        </header>

        <v-card-text class="dialog-body">
          <dl class="detail-fields">
            <div>
              <dt>{{ t('campaign.campaign_id', 'Campaign ID') }}</dt>
              <dd>#{{ selectedCampaign.campaign_id }}</dd>
            </div>
            <div>
              <dt>{{ t('campaign.created_at', 'Created at') }}</dt>
              <dd>{{ formatDate(selectedCampaign.created_at) || '—' }}</dd>
            </div>
            <div class="detail-full">
              <dt>{{ t('campaign.regions', 'Regions') }}</dt>
              <dd v-if="regionsFor(selectedCampaign).length" class="region-list">
                <span v-for="region in regionsFor(selectedCampaign)" :key="region">
                  <Campaign_RegionFlag :country="region" />
                  {{ translateValue('country', region) }}
                </span>
              </dd>
              <dd v-else>—</dd>
            </div>

            <template v-if="campaignType(selectedCampaign) === 'offline'">
              <div>
                <dt>{{ t('campaign.availability_months', 'Available months') }}</dt>
                <dd>{{ detailMonths.join(' · ') || '—' }}</dd>
              </div>
              <div>
                <dt>{{ t('campaign.guarantee_usd', 'Guarantee (USD)') }}</dt>
                <dd>{{ selectedCampaign.offline_details?.guarantee || '—' }}</dd>
              </div>
              <div>
                <dt>{{ t('campaign.expected_attendance', 'Expected attendance') }}</dt>
                <dd>{{ formatNumber(selectedCampaign.offline_details?.expected_attendance) }}</dd>
              </div>
              <div>
                <dt>{{ t('campaign.entourage_including_artist', 'Entourage (including artist)') }}</dt>
                <dd>{{ formatNumber(selectedCampaign.offline_details?.entourage) }}</dd>
              </div>
            </template>

            <template v-else>
              <div>
                <dt>{{ t('campaign.platforms', 'Platforms') }}</dt>
                <dd>{{ platformNames(selectedCampaign).join(' · ') || '—' }}</dd>
              </div>
              <div>
                <dt>{{ t('campaign.budget', 'Budget') }}</dt>
                <dd>{{ selectedCampaign.budget || '—' }}</dd>
              </div>
              <div v-if="selectedCampaign.info?.description" class="detail-full">
                <dt>{{ t('campaign.description', 'Description') }}</dt>
                <dd class="preserve-lines">{{ selectedCampaign.info.description }}</dd>
              </div>
              <div v-if="selectedCampaign.info?.hashtag?.length" class="detail-full">
                <dt>{{ t('campaign.hashtags', 'Hashtags') }}</dt>
                <dd class="region-list">
                  <v-chip v-for="(tag, index) in selectedCampaign.info.hashtag" :key="index" size="small">
                    #{{ String(tag).replace(/^#+/, '') }}
                  </v-chip>
                </dd>
              </div>
              <div v-if="selectedCampaign.info?.url" class="detail-full">
                <dt>{{ t('campaign.url', 'URL') }}</dt>
                <dd>
                  <a v-if="safeLink(selectedCampaign.info.url)" :href="safeLink(selectedCampaign.info.url)" target="_blank" rel="noopener noreferrer">
                    {{ selectedCampaign.info.url }}
                  </a>
                  <span v-else>{{ selectedCampaign.info.url }}</span>
                </dd>
              </div>
            </template>
          </dl>
        </v-card-text>

        <v-card-actions v-if="canSeePerformance(selectedCampaign)" class="dialog-actions">
          <v-btn color="indigo-darken-2" variant="flat" prepend-icon="mdi-chart-line" class="text-none" @click="openPerformance(selectedCampaign)">
            {{ t('campaign.view_performance', 'View performance') }}
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <v-dialog
      :model-value="performanceOpen"
      :fullscreen="smAndDown"
      max-width="960"
      scrollable
      content-class="campaign-proposal-scroll-content"
      aria-labelledby="proposal-performance-title"
      @update:model-value="setPerformanceOpen"
      @after-leave="restorePerformanceFocus"
    >
      <v-card v-if="performanceCampaign" class="performance-card">
        <header class="dialog-heading">
          <div>
            <h2 id="proposal-performance-title">{{ t('campaign.performance_title', { campaignId: performanceCampaign.campaign_id }, 'Campaign {campaignId} Performance') }}</h2>
            <p v-if="artistName(performanceCampaign)" class="artist-name">{{ artistName(performanceCampaign) }}</p>
          </div>
          <v-btn icon="mdi-close" variant="text" :aria-label="t('campaign.close', 'Close')" @click="setPerformanceOpen(false)" />
        </header>

        <v-card-text class="dialog-body">
          <v-skeleton-loader v-if="performanceLoading" type="card" />
          <div v-else-if="performanceError" class="performance-state">
            <v-alert type="error" variant="tonal">
              {{ t('campaign.performance_load_error', 'Could not load campaign performance.') }}
            </v-alert>
            <v-btn variant="outlined" class="text-none" @click="loadPerformance">{{ t('common.retry', 'Retry') }}</v-btn>
          </div>
          <template v-else-if="hasPerformanceData">
            <div class="performance-grid">
              <CampaignPercentCard
                :value="{ ...campaignJSON.campaignPlatformPercentage, colors: ['#4E56C0', '#9B5DE0', '#D78FEE', '#FDCFFA', '#F8F7BA'] }"
                :campaign-id="performanceCampaign.campaign_id"
                :campaign-data="campaignChartPlatformData"
              />
              <CampaignPercentCard
                :value="{ ...campaignJSON.campaignRegionPercentage, colors: ['#4E56C0', '#9B5DE0', '#D78FEE', '#FDCFFA', '#F8F7BA'] }"
                :campaign-id="performanceCampaign.campaign_id"
                :campaign-data="campaignChartRegionData"
              />
              <CampaignPercentCard
                :value="campaignJSON.campaignCountryPercentage"
                :campaign-id="performanceCampaign.campaign_id"
                :campaign-data="campaignChartCountryData"
              />
              <CampaignColumnCard :campaign-id="performanceCampaign.campaign_id" :campaign-data="campaignDetail" />
            </div>
            <div class="performance-table">
              <CampaignDataTable :campaign-id="performanceCampaign.campaign_id" />
            </div>
          </template>
          <p v-else class="performance-empty">{{ t('campaign.no_performance_data', 'Performance data is not available yet.') }}</p>
          <v-alert v-if="exportError" type="error" variant="tonal" class="mt-3">
            {{ t('campaign.export_error', 'Could not export the report. Please try again.') }}
          </v-alert>
        </v-card-text>

        <v-card-actions v-if="performanceData" class="dialog-actions">
          <v-btn
            color="indigo-darken-2"
            variant="outlined"
            prepend-icon="mdi-download-outline"
            class="text-none"
            :loading="exporting"
            @click="exportDialogData"
          >
            {{ t('common.export', 'Export') }}
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <v-dialog v-model="cancelOpen" max-width="460" :persistent="cancelling" aria-labelledby="proposal-cancel-title">
      <v-card class="cancel-card">
        <v-card-title id="proposal-cancel-title">{{ t('campaign.confirm_cancel', 'Confirm cancellation') }}</v-card-title>
        <v-card-text>
          <p v-if="cancelTarget" class="cancel-name">{{ titleFor(cancelTarget) }} · #{{ cancelTarget.campaign_id }}</p>
          <p>{{ t('campaign.confirm_cancel_message', 'Are you sure you want to cancel this campaign?') }}</p>
          <v-alert v-if="cancelError" type="error" variant="tonal" class="mt-3" role="alert">{{ cancelError }}</v-alert>
        </v-card-text>
        <v-card-actions class="dialog-actions">
          <v-btn variant="text" class="text-none" :disabled="cancelling" @click="cancelOpen = false">
            {{ t('campaign.keep_proposal', 'Keep proposal') }}
          </v-btn>
          <v-btn
            color="error"
            variant="flat"
            class="text-none"
            :disabled="cancelTarget?.status !== 'submitted'"
            :loading="cancelling"
            @click="confirmCancel"
          >
            {{ t('campaign.yes_cancel', 'Yes, cancel') }}
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
    <v-snackbar v-model="notificationOpen" color="success" :timeout="3000">{{ notification }}</v-snackbar>
  </section>
</template>

<style scoped>
.proposals-page,
.detail-card,
.performance-card,
.cancel-card {
  --proposal-border: rgba(var(--v-theme-on-surface), 0.12);
  --proposal-muted: rgba(var(--v-theme-on-surface), 0.72);
  --proposal-accent: #4f46e5;
  --proposal-tint: rgba(99, 102, 241, 0.11);
}

.proposals-page.v-theme--dark,
.v-theme--dark .proposals-page,
.v-theme--dark .detail-card {
  --proposal-accent: #a5b4fc;
}

.proposals-page {
  width: min(100%, 75rem);
  margin-inline: auto;
  padding: clamp(1rem, 3vw, 2.5rem);
  background: rgb(var(--v-theme-background));
  color: rgb(var(--v-theme-on-background));
}

.page-heading,
.proposal-toolbar,
.proposal-badges,
.proposal-actions,
.proposal-meta,
.dialog-heading,
.region-list,
.region-list > span {
  display: flex;
  align-items: center;
  gap: 0.65rem;
}

.page-heading {
  justify-content: space-between;
  gap: 1rem;
  margin-bottom: 1.4rem;
}

.page-heading h1 {
  margin: 0;
  font-size: clamp(1.75rem, 4vw, 2.5rem);
  font-weight: 750;
  line-height: 1.15;
  letter-spacing: -0.03em;
}

.list-panel {
  border: 1px solid var(--proposal-border);
  border-radius: 1.15rem;
  background: rgb(var(--v-theme-surface));
  color: rgb(var(--v-theme-on-surface));
  box-shadow: 0 2px 10px rgba(15, 23, 42, 0.06);
}

.proposal-toolbar {
  display: grid;
  grid-template-columns: auto minmax(10rem, 1fr) minmax(8.5rem, 0.35fr);
  gap: 0.85rem;
  padding: 1rem 1.2rem;
  border-bottom: 1px solid var(--proposal-border);
}

.proposal-types {
  min-height: 44px;
  border: 1px solid var(--proposal-border);
  border-radius: 0.65rem;
}

.proposal-types :deep(.v-btn) {
  min-width: 3.5rem;
  padding-inline: 0.7rem;
}

.proposal-types :deep(.v-btn--active) {
  --v-activated-opacity: 0;
  background-color: var(--proposal-tint);
  color: var(--proposal-accent);
  box-shadow: inset 0 -2px var(--proposal-accent);
}

.proposal-filter :deep(.v-field--focused .v-field__outline),
.proposal-performance-action,
.detail-fields a {
  color: var(--proposal-accent);
}

.proposal-type-chip,
.empty-state-icon {
  background-color: var(--proposal-tint);
  color: rgb(var(--v-theme-on-surface));
}

.proposal-list {
  margin: 0;
  padding: 0;
  list-style: none;
}

.proposal-row {
  display: grid;
  grid-template-columns: minmax(12rem, 1.2fr) minmax(9rem, 1fr) auto;
  align-items: center;
  gap: 1.2rem;
  padding: 1.15rem 1.2rem;
}

.proposal-row + .proposal-row {
  border-top: 1px solid var(--proposal-border);
}

.proposal-identity,
.proposal-facts,
.proposal-name > div,
.dialog-heading > div,
.detail-fields > div,
.performance-grid > * {
  min-width: 0;
}

.proposal-badges,
.proposal-meta,
.region-list,
.proposal-actions {
  flex-wrap: wrap;
}

.proposal-identity h2,
.dialog-heading h2,
.list-state h2 {
  margin: 0.4rem 0 0;
  font-size: 1rem;
  font-weight: 700;
  line-height: 1.35;
  overflow-wrap: anywhere;
}

.artist-name,
.proposal-meta,
.proposal-facts dt,
.detail-fields dt,
.empty-state p,
.performance-empty,
.more-regions {
  color: var(--proposal-muted);
}

.artist-name,
.proposal-meta {
  margin-top: 0.25rem;
  font-size: 0.85rem;
}

.artist-name {
  overflow-wrap: anywhere;
}

.proposal-name {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  margin-top: 0.4rem;
}

.proposal-name h2 {
  margin-top: 0;
}

.artist-thumbnail {
  background: var(--proposal-tint);
  color: rgb(var(--v-theme-on-surface));
}

.artist-thumbnail :deep(.v-img__error) {
  display: grid;
  place-items: center;
}

.proposal-meta {
  gap: 0.35rem 0.65rem;
  font-variant-numeric: tabular-nums;
  overflow-wrap: anywhere;
}

.proposal-facts {
  display: grid;
  gap: 0.45rem;
  margin: 0;
}

.proposal-facts dt,
.detail-fields dt {
  font-size: 0.8rem;
}

.proposal-facts dd,
.detail-fields dd {
  margin: 0.15rem 0 0;
  font-size: 0.875rem;
  overflow-wrap: anywhere;
}

.region-list,
.region-list > span {
  gap: 0.3rem 0.5rem;
}

.region-list > span {
  display: inline-flex;
}

.proposal-actions {
  justify-content: flex-end;
  gap: 0.3rem;
}

.proposal-actions > .v-btn,
.page-heading > .v-btn,
.dialog-actions > .v-btn {
  min-height: 44px;
}

.list-placeholder {
  padding: 0.4rem;
}

.list-state,
.performance-state {
  display: grid;
  justify-items: start;
  gap: 0.8rem;
  padding: 1.25rem;
}

.empty-state {
  justify-items: center;
  padding: clamp(2rem, 6vw, 4rem) 1.25rem;
  text-align: center;
}

.empty-state h2,
.empty-state p {
  margin: 0;
}

.empty-state-icon {
  display: inline-grid;
  width: 2.65rem;
  height: 2.65rem;
  place-items: center;
  border-radius: 0.85rem;
}

:global(.campaign-proposal-detail.v-overlay__content) {
  height: 100%;
  max-height: 100%;
  margin: 0 0 0 auto;
}

:global(.v-dialog > .v-overlay__content.campaign-proposal-scroll-content) {
  overflow: hidden;
}

:global(.v-dialog > .v-overlay__content.campaign-proposal-scroll-content > .v-card) {
  min-height: 0;
  overflow: hidden;
}

.detail-card {
  height: 100%;
}

.dialog-heading {
  flex-shrink: 0;
  align-items: start;
  justify-content: space-between;
  padding: 1.25rem;
  border-bottom: 1px solid var(--proposal-border);
}

.dialog-heading h2 {
  font-size: 1.25rem;
}

.dialog-body {
  min-height: 0;
  padding: 1.25rem;
  overflow-y: auto;
  overscroll-behavior-y: contain;
}

.dialog-actions {
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 0.5rem;
  padding: 0.85rem 1.25rem;
  border-top: 1px solid var(--proposal-border);
}

.detail-fields,
.performance-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1.05rem;
  margin: 0;
}

.detail-full {
  grid-column: 1 / -1;
}

.preserve-lines {
  white-space: pre-wrap;
}

.performance-table {
  margin-top: 1rem;
  overflow-x: auto;
}

.performance-state {
  padding: 0;
}

.cancel-name {
  margin-bottom: 0.5rem;
  font-weight: 650;
  overflow-wrap: anywhere;
}

@media (min-width: 841px) {
  .proposal-actions {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 44px;
    grid-template-rows: repeat(2, minmax(44px, auto));
    align-self: start;
    align-items: start;
    width: 12.5rem;
  }

  .proposal-details-action {
    grid-area: 1 / 1;
  }

  .proposal-menu-action {
    grid-area: 1 / 2;
    width: 44px;
    height: 44px;
  }

  .proposal-performance-action {
    grid-area: 2 / 1 / 3 / -1;
  }

  .proposal-details-action :deep(.v-btn__content),
  .proposal-performance-action :deep(.v-btn__content) {
    min-width: 0;
    white-space: normal;
    text-align: center;
  }
}

@media (max-width: 840px) {
  .proposal-row {
    grid-template-columns: minmax(0, 1fr) minmax(0, 0.9fr);
  }

  .proposal-actions {
    grid-column: 1 / -1;
    justify-content: flex-start;
  }
}

@media (max-width: 600px) {
  .page-heading {
    align-items: flex-start;
    margin-bottom: 1rem;
  }

  .proposal-toolbar {
    grid-template-columns: minmax(0, 1fr) minmax(7rem, 0.7fr);
    padding: 0.85rem;
  }

  .proposal-types {
    grid-column: 1 / -1;
    justify-self: start;
  }

  .proposal-row,
  .performance-grid {
    grid-template-columns: minmax(0, 1fr);
  }

  .proposal-row {
    gap: 0.75rem;
    padding: 1rem 0.85rem;
  }

  .proposal-facts {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 360px) {
  .page-heading {
    flex-wrap: wrap;
  }

  .proposal-toolbar,
  .detail-fields {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
