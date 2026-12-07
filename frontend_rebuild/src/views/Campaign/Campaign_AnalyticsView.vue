<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import axios from '@/axios'
import { useUserStore } from '@/stores/user.js'
import CampaignLineChart from '@/views/Campaign/components/Campaign_LineChart.vue'
import CampaignKpiCard from '@/views/Campaign/components/Campaign_KpiCard.vue'
import CampaignPlatformGrowthCard from '@/views/Campaign/components/Campaign_PlatformGrowthCard.vue'
import MiniKpiCard from '@/views/Campaign/components/Campaign_MiniKpiCard.vue'
import { exportWorkbook } from '@/libs/xlsx-export.js'

const { t, locale } = useI18n({ useScope: 'global' })
const userStore = useUserStore()

const selectedArtist = ref(null)
const selectedCampaign = ref(null)
const campaignOptions = ref([])
const listStatus = ref('idle')
const reportStatus = ref('idle')
const cityStatus = ref('idle')
const data = ref(null)
const miniKpiData = ref(null)
const audienceData = ref(null)
const exporting = ref(false)
const exportError = ref(false)
let listRequest
let reportRequest

const artistOptions = computed(() =>
  (userStore.followedArtists ?? []).filter(artist => artist?.id).map(artist => {
    const english = artist.english_name?.trim() || ''
    const korean = artist.korean_name?.trim() || ''
    return {
      id: artist.id,
      name: english || korean || t('campaign.artist'),
      subtitle: english && korean !== english ? korean : '',
      image: artist.image || artist.image_url || '',
    }
  }),
)
const artistOptionProps = artist => ({
  subtitle: artist.subtitle || undefined,
  prependAvatar: artist.image || undefined,
  prependIcon: artist.image ? undefined : 'mdi-account-outline',
  lines: artist.subtitle ? 'two' : 'one',
})

const currentReport = computed(() =>
  campaignOptions.value.find(campaign => campaign.id === selectedCampaign.value),
)
const noCampaigns = computed(() =>
  Boolean(selectedArtist.value) && listStatus.value === 'ready' && campaignOptions.value.length === 0,
)
const displayLocale = computed(() =>
  ({ en: 'en-US', kr: 'ko-KR', tw: 'zh-TW', hk: 'zh-HK', cn: 'zh-CN' })[locale.value] ?? locale.value,
)
const dateFormatter = computed(() =>
  new Intl.DateTimeFormat(displayLocale.value, { dateStyle: 'medium', timeZone: 'UTC' }),
)
const datePart = value => typeof value === 'string'
  ? value.match(/^\d{4}-\d{2}-\d{2}(?=T|$)/)?.[0] || ''
  : ''
const dateFor = (value) => {
  const day = datePart(value)
  const date = day && new Date(`${day}T00:00:00Z`)
  return date && !Number.isNaN(date.getTime()) ? dateFormatter.value.format(date) : ''
}
const reportPeriod = computed(() => {
  const start = dateFor(data.value?.period?.start)
  const end = dateFor(data.value?.period?.end)
  return start && end ? `${start} – ${end}` : ''
})
const campaignOptionsForSelect = computed(() => campaignOptions.value.map(campaign => ({
  ...campaign,
  label: [campaign.title || `#${campaign.id}`, dateFor(campaign.approvedAt)].filter(Boolean).join(' · '),
})))

const growthEntries = computed(() =>
  Object.entries(data.value?.followers_growth ?? {}).filter(([, result]) =>
    result && typeof result === 'object' && !Array.isArray(result) && Object.keys(result).length > 0,
  ),
)
const audienceCities = computed(() => Array.isArray(audienceData.value?.cities) ? audienceData.value.cities : [])
const hasCityKpis = computed(() =>
  Boolean(miniKpiData.value && Object.values(miniKpiData.value).some(value =>
    value && typeof value === 'object' && Object.keys(value).length > 0,
  )),
)
const canExport = computed(() => userStore.isPremium && (growthEntries.value.length > 0 || audienceCities.value.length > 0))

const clearReport = () => {
  reportRequest?.abort()
  data.value = null
  miniKpiData.value = null
  audienceData.value = null
  reportStatus.value = 'idle'
  cityStatus.value = 'idle'
  exportError.value = false
}

const loadCampaigns = async () => {
  listRequest?.abort()
  campaignOptions.value = []
  selectedCampaign.value = null
  clearReport()

  const artistId = selectedArtist.value
  listStatus.value = 'idle'
  if (!artistId) return

  const request = new AbortController()
  listRequest = request
  listStatus.value = 'loading'

  try {
    const response = await axios.get('/campaign/v1/list', {
      params: { artist_id: artistId },
      signal: request.signal,
    })
    if (request.signal.aborted || selectedArtist.value !== artistId) return

    const records = response.data?.data
    if (!Array.isArray(records)) throw new Error('Expected a campaign list')
    campaignOptions.value = records.map(record => {
      // Older deployments use campaign_name for the public campaign ID.
      const id = record?.campaign_id || record?.campaign_name
      if (typeof id !== 'string' || !id.trim()) throw new Error('Missing campaign ID')
      return { id, title: record.title, approvedAt: record.approved_at }
    })
    listStatus.value = 'ready'

    if (campaignOptions.value.length === 1) selectedCampaign.value = campaignOptions.value[0].id
  } catch {
    if (!request.signal.aborted && selectedArtist.value === artistId) listStatus.value = 'error'
  }
}

const loadCityInsights = async (spotifyId, start, request) => {
  cityStatus.value = 'loading'
  try {
    const response = await axios.get('/spotify/v1/top-city/growth', {
      params: { artist_id: spotifyId, start },
      signal: request.signal,
    })
    if (request.signal.aborted) return

    const cities = response.data?.data
    if (response.data?.status !== 'success') throw new Error('Could not load Spotify city data')
    miniKpiData.value = cities?.kpi ?? null
    audienceData.value = cities?.chart ?? null
    cityStatus.value = hasCityKpis.value || audienceCities.value.length ? 'ready' : 'empty'
  } catch {
    if (!request.signal.aborted) cityStatus.value = 'error'
  }
}

const loadReport = async () => {
  clearReport()
  const artistId = selectedArtist.value
  const campaign = currentReport.value
  if (!campaign || !userStore.isPremium) return

  // The report period depends on the approval date.
  if (campaign.approvedAt === null) {
    reportStatus.value = 'empty'
    return
  }

  const request = new AbortController()
  reportRequest = request
  reportStatus.value = 'loading'
  const isCurrent = () => !request.signal.aborted
    && selectedArtist.value === artistId && selectedCampaign.value === campaign.id

  try {
    const response = await axios.get(`/campaign/v1/${encodeURIComponent(campaign.id)}/follower-growth`, {
      signal: request.signal,
    })
    if (!isCurrent()) return

    const report = response.data?.data
    if (report === null) {
      reportStatus.value = 'empty'
      return
    }
    if (!report || typeof report !== 'object' || Array.isArray(report)) throw new Error('Expected a campaign report')
    data.value = report
    reportStatus.value = 'ready'

    const start = datePart(report.period?.start)
    if (report.spotify_id && start) await loadCityInsights(report.spotify_id, start, request)
  } catch (error) {
    if (isCurrent()) reportStatus.value = error.response?.status === 403 ? 'forbidden' : 'error'
  }
}

watch(selectedArtist, loadCampaigns)
watch([selectedCampaign, () => userStore.isPremium], loadReport)
watch(artistOptions, (artists) => {
  if (artists.some(artist => artist.id === selectedArtist.value)) return
  selectedArtist.value = artists.length === 1 ? artists[0].id : null
}, { immediate: true })
onBeforeUnmount(() => {
  listRequest?.abort()
  reportRequest?.abort()
})

const exportData = async () => {
  const report = data.value
  if (!report || !canExport.value || exporting.value) return

  const campaignId = report.campaign_id || selectedCampaign.value
  const periodStart = datePart(report.period?.start)
  const periodEnd = datePart(report.period?.end)
  const campaignGrowth = growthEntries.value.map(([platform, result]) => ({
    campaign_id: campaignId,
    period_start: periodStart,
    period_end: periodEnd,
    platform,
    before: result.before?.follower ?? result.before?.threads_follower ?? '',
    after: result.after?.follower ?? result.after?.threads_follower ?? '',
    growth: result.growth ?? '',
    percentage: result.percentage ?? '',
  }))
  const cityGrowth = audienceCities.value.map(city => ({
    city: city.city,
    country: city.country,
    before: city.before ?? '',
    after: city.after ?? '',
    growth_pct: city.growth_pct ?? '',
  }))
  const sheets = [{ name: 'Artist', rows: [{ artist: report.artist || '' }] }]
  if (campaignGrowth.length) sheets.push({ name: 'Follower Growth', rows: campaignGrowth })
  if (cityGrowth.length) sheets.push({ name: 'Audience Cities', rows: cityGrowth })

  exporting.value = true
  exportError.value = false
  try {
    await exportWorkbook(sheets, `Campaign_${campaignId}_Report.xlsx`)
  } catch {
    if (data.value === report) exportError.value = true
  } finally {
    exporting.value = false
  }
}
</script>

<template>
  <section class="analytics-page" aria-labelledby="analytics-title">
    <div class="analytics-shell">
      <header class="page-header">
        <h1 id="analytics-title">{{ t('menu.campaign_online_performance', 'Online Performance') }}</h1>
        <v-btn
          color="indigo-darken-2"
          prepend-icon="mdi-download-outline"
          class="text-none"
          :disabled="!canExport"
          :loading="exporting"
          @click="exportData"
        >
          {{ t('export', 'Export') }}
        </v-btn>
      </header>

      <div class="analytics-filters">
        <v-select
          v-model="selectedArtist"
          :items="artistOptions"
          :item-props="artistOptionProps"
          item-title="name"
          item-value="id"
          :label="t('campaign.artist')"
          :placeholder="t('campaign.select_artist')"
          :no-data-text="t('campaign.no_followed_artists')"
          variant="outlined"
          density="comfortable"
          hide-details
        >
          <template #selection="{ item }">
            <span class="artist-selection">
              <v-avatar
                :image="item.raw.image || undefined"
                :icon="item.raw.image ? undefined : 'mdi-account-outline'"
                color="indigo-lighten-5"
                size="28"
                aria-hidden="true"
              />
              <span>{{ [item.raw.name, item.raw.subtitle].filter(Boolean).join(' · ') }}</span>
            </span>
          </template>
        </v-select>

        <v-select
          v-model="selectedCampaign"
          :items="campaignOptionsForSelect"
          item-title="label"
          item-value="id"
          :label="t('campaign.campaign')"
          :placeholder="t('campaign.select_campaign', 'Select Campaign')"
          :loading="listStatus === 'loading'"
          :disabled="listStatus !== 'ready' || campaignOptions.length === 0"
          variant="outlined"
          density="comfortable"
          hide-details
        />
      </div>

      <v-alert v-if="exportError" type="error" variant="tonal" class="mb-4">
        {{ t('campaign.export_error', 'Could not export the report. Please try again.') }}
      </v-alert>

      <div v-if="noCampaigns" class="empty-report">
        <div class="empty-report-preview" aria-hidden="true" inert>
          <div class="empty-preview-cards">
            <div v-for="card in 3" :key="card" class="empty-preview-card">
              <span></span>
              <span></span>
            </div>
          </div>
          <div class="empty-preview-chart">
            <span v-for="bar in 8" :key="bar"></span>
          </div>
        </div>
        <div class="analytics-state">
          <h2>{{ t('campaign.no_approved_online_campaigns', 'No approved online campaigns for this artist') }}</h2>
          <p>{{ t('campaign.no_approved_online_campaigns_hint', 'Submit an online proposal. Its report will be available after approval when data is ready.') }}</p>
          <v-btn to="/campaign/posts/create" color="indigo-darken-2" class="text-none" prepend-icon="mdi-plus">
            {{ t('campaign.create_first_campaign') }}
          </v-btn>
        </div>
      </div>

      <v-alert v-else-if="listStatus === 'error'" type="error" variant="tonal">
        {{ t('campaign.campaign_list_error', 'Could not load campaigns for this artist.') }}
        <v-btn variant="text" class="text-none" @click="loadCampaigns">
          {{ t('common.retry', 'Retry') }}
        </v-btn>
      </v-alert>

      <div v-else-if="listStatus === 'loading' || reportStatus === 'loading'" class="analytics-panel">
        <p class="state-message" role="status">{{ t('campaign.loading_campaign') }}</p>
        <v-skeleton-loader aria-hidden="true" type="heading, paragraph" />
      </div>

      <div v-else-if="listStatus === 'ready' && !userStore.isPremium" class="analytics-panel analytics-state">
        <h2>{{ t('campaign.premium_report_title', 'Premium campaign reports') }}</h2>
        <p>{{ t('campaign.premium_report_hint', 'Upgrade to Premium to access campaign follower growth reports.') }}</p>
        <v-btn to="/profile" color="indigo-darken-2" class="text-none">
          {{ t('campaign.upgrade_now', 'Upgrade Now') }}
        </v-btn>
      </div>

      <v-alert v-else-if="reportStatus === 'forbidden'" type="warning" variant="tonal">
        {{ t('campaign.report_access_denied', 'You do not have access to this campaign report.') }}
      </v-alert>

      <v-alert v-else-if="reportStatus === 'error'" type="error" variant="tonal">
        {{ t('campaign.performance_load_error', 'Could not load campaign performance.') }}
        <v-btn variant="text" class="text-none" @click="loadReport">
          {{ t('common.retry', 'Retry') }}
        </v-btn>
      </v-alert>

      <v-alert v-else-if="reportStatus === 'empty'" type="info" variant="tonal">
        {{ t('campaign.no_performance_data', 'Performance data is not available yet.') }}
      </v-alert>

      <div v-else-if="reportStatus === 'ready' && data" class="analytics-report">
        <header class="analytics-panel report-header">
          <div>
            <h2>{{ currentReport?.title || `#${selectedCampaign}` }}</h2>
            <p v-if="data.artist">{{ data.artist }}</p>
          </div>
          <dl v-if="reportPeriod">
            <dt>{{ t('campaign.report_period_utc', 'Report period (UTC)') }}</dt>
            <dd>{{ reportPeriod }}</dd>
          </dl>
        </header>

        <template v-if="growthEntries.length">
          <CampaignKpiCard :data="data" />
          <section class="analytics-panel trend-panel">
            <h2>{{ t('campaign.follower_growth_trend', 'Follower Growth Trend') }}</h2>
            <CampaignLineChart :data="data" />
          </section>
          <CampaignPlatformGrowthCard :data="data" />
        </template>
        <v-alert v-else type="info" variant="tonal">
          {{ t('campaign.no_follower_growth', 'Follower growth data is not available yet.') }}
        </v-alert>

        <section v-if="cityStatus !== 'idle'" class="analytics-panel city-section">
          <h2>{{ t('campaign.spotify_city_insights', 'Spotify City Insights') }}</h2>
          <MiniKpiCard v-if="hasCityKpis" :kpi="miniKpiData" />
          <p v-if="cityStatus === 'loading'" role="status">
            {{ t('campaign.loading_city_insights', 'Loading Spotify city data.') }}
          </p>
          <p v-else-if="cityStatus === 'empty'">
            {{ t('campaign.no_city_data', 'Spotify city data is not available for this period.') }}
          </p>
          <p v-else-if="cityStatus === 'error'" role="status">
            {{ t('campaign.city_insights_error', 'Could not load Spotify city data.') }}
          </p>
          <p v-else-if="!hasCityKpis">
            {{ t('campaign.city_breakdown_in_export', 'The detailed city breakdown is included in the Excel report.') }}
          </p>
        </section>
      </div>

      <div v-else class="analytics-panel analytics-state">
        <p>{{ artistOptions.length ? t('campaign.please_select') : t('campaign.no_followed_artists') }}</p>
      </div>
    </div>
  </section>
</template>

<style scoped>
.analytics-page {
  --analytics-surface: rgb(var(--v-theme-surface));
  --analytics-border: rgba(var(--v-theme-on-surface), 0.12);
  --analytics-muted: rgba(var(--v-theme-on-surface), 0.72);
  --analytics-tint: rgba(99, 102, 241, 0.11);
  background: rgb(var(--v-theme-background));
  color: rgb(var(--v-theme-on-background));
  padding: clamp(1rem, 3vw, 2.5rem);
  min-height: 100%;
}

.analytics-shell {
  max-width: 72rem;
  margin-inline: auto;
  min-width: 0;
}

.page-header,
.report-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.75rem 1.25rem;
}

.page-header {
  gap: 1rem;
  margin-bottom: 1.4rem;
}

.page-header h1 {
  margin: 0;
  font-size: clamp(1.75rem, 4vw, 2.5rem);
  font-weight: 750;
  line-height: 1.15;
  letter-spacing: -0.03em;
  overflow-wrap: anywhere;
}

.analytics-filters {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.75rem;
  margin-bottom: 1.25rem;
}

.artist-selection {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  min-width: 0;
}

.artist-selection > span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.analytics-panel {
  min-width: 0;
  padding: clamp(0.9rem, 2.5vw, 1.5rem);
  border: 1px solid var(--analytics-border);
  border-radius: 1rem;
  background: var(--analytics-surface);
  color: rgb(var(--v-theme-on-surface));
}

.analytics-report {
  display: grid;
  gap: 1rem;
}

.report-header h2,
.analytics-state h2,
.trend-panel h2,
.city-section h2 {
  margin: 0;
  font-size: 1.125rem;
  line-height: 1.35;
  overflow-wrap: anywhere;
}

.trend-panel h2,
.city-section h2 {
  margin-bottom: 0.75rem;
}

.report-header p,
.report-header dt,
.city-section p,
.analytics-state p,
.state-message {
  color: var(--analytics-muted);
  overflow-wrap: anywhere;
}

.report-header dl {
  margin: 0;
}

.report-header dd {
  margin: 0;
  font-weight: 600;
}

.analytics-state {
  display: grid;
  justify-items: center;
  gap: 0.75rem;
  text-align: center;
  padding: 1.5rem;
}

.analytics-state p {
  max-width: 33rem;
  margin: 0;
}

.empty-report {
  display: grid;
  position: relative;
  isolation: isolate;
  overflow: hidden;
  place-items: center;
  border: 1px solid var(--analytics-border);
  border-radius: 1rem;
  padding: clamp(1rem, 4vw, 2.5rem);
}

.empty-report .analytics-state {
  grid-area: 1 / 1;
  position: relative;
  min-width: 0;
  max-width: 34rem;
  color: rgb(var(--v-theme-on-surface));
  border: 1px solid var(--analytics-border);
  border-radius: 1rem;
  background: var(--analytics-surface);
}

.empty-report-preview {
  grid-area: 1 / 1;
  width: 100%;
  min-width: 0;
  filter: blur(5px);
  opacity: 0.66;
  pointer-events: none;
}

.empty-preview-cards,
.empty-preview-chart {
  display: grid;
  gap: 0.75rem;
}

.empty-preview-cards {
  grid-template-columns: repeat(3, minmax(0, 1fr));
  margin-bottom: 1rem;
}

.empty-preview-card,
.empty-preview-chart {
  padding: clamp(0.5rem, 2vw, 1rem);
  border-radius: 0.8rem;
  background: var(--analytics-surface);
}

.empty-preview-card span,
.empty-preview-chart span {
  display: block;
  border-radius: 0.35rem;
  background: var(--analytics-tint);
}

.empty-preview-card span {
  width: 65%;
  height: 0.75rem;
  margin: 0.4rem 0;
}

.empty-preview-card span + span {
  width: 45%;
  height: 1.25rem;
}

.empty-preview-chart {
  height: 13rem;
  grid-template-columns: repeat(8, minmax(0, 1fr));
  align-items: end;
}

.empty-preview-chart span {
  height: 64%;
}

.empty-preview-chart span:nth-child(3n) {
  height: 91%;
}

.empty-preview-chart span:nth-child(3n + 1) {
  height: 38%;
}

@media (max-width: 600px) {
  .page-header {
    align-items: flex-start;
    margin-bottom: 1rem;
  }

  .analytics-filters {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
