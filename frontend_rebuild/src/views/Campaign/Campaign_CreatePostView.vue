<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import axios from '@/axios'
import { regions } from '@/libs/utils'
import { useUserStore } from '@/stores/user.js'
import instagramIcon from '@/assets/icons/instagram.svg'
import tiktokIcon from '@/assets/icons/tiktok.svg'
import youtubeIcon from '@/assets/icons/youtube.svg'
import xiaohongshuIcon from '@/assets/icons/xiaohongshu.svg'
import bilibiliIcon from '@/assets/icons/bilibili.svg'
import Campaign_OfflineProposalForm from '@/views/Campaign/components/Campaign_OfflineProposalForm.vue'
import Campaign_RegionFlag from '@/views/Campaign/components/Campaign_RegionFlag.vue'

const { t } = useI18n({ useScope: 'global' })
const router = useRouter()
const userStore = useUserStore()

const normalizeRegionName = (name) => name === 'China' ? 'Mainland China' : name

const sortRegionNames = (names) => [...new Set(names.map(normalizeRegionName))]
  .sort((first, second) => first.localeCompare(second, 'en'))

const campaignRegions = {
  Asia: sortRegionNames([...(regions.Asia ?? []), 'Mainland China', 'Macau']),
  'North America': sortRegionNames((regions['North America'] ?? []).filter((country) => country !== 'Mexico')),
  'South America': sortRegionNames([...(regions['South America'] ?? []), 'Mexico']),
  Europe: sortRegionNames(regions.Europe ?? []),
  Oceania: sortRegionNames(regions.Oceania ?? []),
}

const proposalTypes = [
  { value: 'online', icon: 'mdi-bullhorn-outline', title: 'Propose Online Campaign', description: 'Promote your artist across social platforms.' },
  { value: 'offline', icon: 'mdi-calendar-star', title: 'Propose Offline Event', description: 'Share available months and the event requirements.' },
]

const platforms = [
  { name: 'Instagram', icon: instagramIcon },
  { name: 'Tiktok', icon: tiktokIcon },
  { name: 'YouTube', icon: youtubeIcon },
  { name: 'Rednote', icon: xiaohongshuIcon },
  { name: 'Bilibili', icon: bilibiliIcon },
]

const budgetOptions = [
  'Less than US$100',
  'US$100 - US$1,000',
  'US$1,000 - US$5,000',
  'US$5,000 - US$10,000',
  'More than US$10,000',
]

const initialStep = { id: 'artist', title: 'campaign.select_artist', icon: 'mdi-account-outline' }
const onlineSteps = [
  { id: 'region', title: 'campaign.select_region', icon: 'mdi-earth' },
  { id: 'platform', title: 'campaign.select_platform', icon: 'mdi-cellphone' },
  { id: 'budget', title: 'campaign.budget', icon: 'mdi-cash' },
  { id: 'post', title: 'campaign.post', icon: 'mdi-text-box-outline' },
  { id: 'complete', title: 'campaign.complete', icon: 'mdi-clipboard-check-outline' },
]
const offlineStep = { id: 'offline', title: 'campaign.offline_event_details', fallback: 'Offline event details', icon: 'mdi-calendar-star' }

const followedArtists = computed(() => (userStore.followedArtists ?? []).filter((artist) => artist?.id))
const selectedArtist = ref(null)
const proposalType = ref(null)
const step = ref('artist')
const stepHeading = ref(null)
const attempted = ref(false)
const onlineSubmitting = ref(false)
const offlineSubmitting = ref(false)
const submitted = ref(false)
const submitError = ref('')
const isSubmitting = computed(() => onlineSubmitting.value || offlineSubmitting.value)
const selectedRegions = ref([])
const selectedPlatforms = ref([])
const budget = ref(null)
const emptyPost = () => ({ title: '', description: '', hashtag: [], url: '' })
const emptyOfflineDraft = () => ({
  region: [],
  monthInput: '',
  availabilityMonths: [],
  guaranteeMin: '',
  guaranteeMax: '',
  expectedAttendance: '',
  entourage: '',
})
const post = ref(emptyPost())
const hashtagInput = ref('')
const offlineDraft = ref(emptyOfflineDraft())

const storageScope = computed(() => userStore.firebase_id
  ? `mishkan:campaign-proposal:v1:${encodeURIComponent(userStore.firebase_id)}`
  : '')
const draftKey = computed(() => storageScope.value && selectedArtist.value?.id && proposalType.value
  ? `${storageScope.value}:${encodeURIComponent(selectedArtist.value.id)}:${proposalType.value}`
  : '')
const draftStatus = ref('')
let loadedDraftKey = ''
let resumeArtistId = null
let resumeFromStorage = false

const getStoredDraft = (key) => {
  try {
    return window.localStorage.getItem(key)
  } catch {
    draftStatus.value = 'unavailable'
    return null
  }
}

const readDraft = (key) => {
  try {
    const record = JSON.parse(getStoredDraft(key))
    return record && typeof record === 'object' && !Array.isArray(record) ? record : {}
  } catch {
    return {}
  }
}

const storeDraft = (key, content) => {
  try {
    window.localStorage.setItem(key, JSON.stringify(content))
    return true
  } catch {
    draftStatus.value = 'unavailable'
    return false
  }
}

const draftText = (value) => typeof value === 'string' ? value : ''
const draftNumber = (value) => typeof value === 'number' && Number.isFinite(value) ? value : draftText(value)
const draftList = (value) => Array.isArray(value) ? value.filter((item) => typeof item === 'string') : []

watch(step, async () => {
  attempted.value = false
  await nextTick()
  stepHeading.value?.focus()
})

const artistOptionProps = (artist) => ({
  subtitle: artist.korean_name,
  prependAvatar: artist.image || undefined,
  prependIcon: artist.image ? undefined : 'mdi-account',
  lines: 'two',
})

const steps = computed(() => {
  if (proposalType.value === 'online') return [initialStep, ...onlineSteps]
  if (proposalType.value === 'offline') return [initialStep, offlineStep]
  return [initialStep]
})
const currentIndex = computed(() => steps.value.findIndex(({ id }) => id === step.value))
const currentStep = computed(() => steps.value[currentIndex.value] ?? initialStep)
const stepTitle = ({ title, fallback }) => fallback ? t(title, fallback) : t(title)
const isReview = computed(() => step.value === 'complete')
const translateOption = (namespace, name) => t(`${namespace}.${name.toLowerCase().replace(/\s+/g, '_')}`, name)

const regionOptions = computed(() => Object.entries(campaignRegions).flatMap(([group, countries]) => [
  {
    value: `region-heading:${group}`,
    title: translateOption('country', group),
    type: 'subheader',
    props: { disabled: true },
  },
  ...countries.map((name) => ({ value: name, title: translateOption('country', name) })),
]))

const normalizedUrl = computed(() => {
  const input = post.value.url?.trim()
  if (!input) return ''
  if (/\s/.test(input)) return null

  try {
    const hasScheme = /^[a-z][a-z\d+.-]*:\/\//i.test(input)
    const url = new URL(hasScheme ? input : `https://${input}`)
    return ['http:', 'https:'].includes(url.protocol) && !url.username && !url.password ? url.href : null
  } catch {
    return null
  }
})

const setHashtags = (values) => {
  post.value.hashtag = [...new Set((values ?? [])
    .map((tag) => tag.trim().replace(/^#+/, ''))
    .filter(Boolean)
    .map((tag) => `#${tag}`))]
}

const validation = computed(() => ({
  artist: !selectedArtist.value?.id
    ? t('campaign.artist_required', 'Select an artist.')
    : !proposalType.value && t('campaign.proposal_type_required', 'Choose a proposal type.'),
  region: !selectedRegions.value.length && t('campaign.region_required', 'Select at least one market.'),
  platform: !selectedPlatforms.value.length && t('campaign.platform_required', 'Select at least one platform.'),
  budget: !budget.value && t('campaign.budget_required', 'Select a budget range.'),
  title: !post.value.title?.trim() && t('campaign.title_required', 'Enter a title.'),
  description: !post.value.description?.trim() && t('campaign.description_required', 'Enter a description.'),
  hashtag: !post.value.hashtag.length && t('campaign.hashtags_required', 'Add at least one hashtag.'),
  url: normalizedUrl.value === null && t('campaign.url_invalid', 'Enter a valid HTTP or HTTPS link.'),
}))

const postError = computed(() => validation.value.title || validation.value.description || validation.value.hashtag || validation.value.url)
const stepError = (id) => id === 'post' ? postError.value : validation.value[id]

const goBack = (index = currentIndex.value - 1) => {
  if (isSubmitting.value || submitted.value || index < 0 || index >= currentIndex.value) return
  step.value = steps.value[index].id
}

const returnToProposals = async () => {
  submitted.value = true
  if (draftKey.value) {
    try {
      window.localStorage.removeItem(draftKey.value)
      const activeKey = `${storageScope.value}:active`
      const active = readDraft(activeKey)
      if (active.artistId === selectedArtist.value?.id && active.proposalType === proposalType.value) {
        window.localStorage.removeItem(activeKey)
      }
    } catch {
      draftStatus.value = 'unavailable'
    }
  }
  try {
    await router.push('/campaign/posts')
  } catch {
    // The confirmation link stays available if navigation fails.
  }
}

const submitOnline = async () => {
  const invalidStep = steps.value.find(({ id }) => stepError(id))
  if (invalidStep) {
    step.value = invalidStep.id
    await nextTick()
    attempted.value = true
    return
  }

  onlineSubmitting.value = true
  submitError.value = ''
  try {
    await axios.post('/campaign/v1/create', {
      firebase_id: userStore.firebase_id,
      email: userStore.email,
      artist_id: selectedArtist.value.id,
      artist_en_name: selectedArtist.value.english_name,
      artist_kr_name: selectedArtist.value.korean_name,
      region: selectedRegions.value,
      platform: selectedPlatforms.value,
      budget: budget.value,
      info: {
        title: post.value.title.trim(),
        description: post.value.description.trim(),
        hashtag: post.value.hashtag,
        url: normalizedUrl.value,
      },
      status: 'submitted',
    }, { headers: { 'Content-Type': 'application/json' } })
  } catch (error) {
    const apiError = error.response?.data?.error ?? error.response?.data?.err
    submitError.value = typeof apiError === 'string' && error.response.status < 500
      ? apiError
      : t('campaign.submit_error', 'Unable to submit. Please try again.')
    return
  } finally {
    onlineSubmitting.value = false
  }

  await returnToProposals()
}

const advance = async () => {
  const requestedStep = step.value
  if (draftKey.value !== loadedDraftKey) {
    await nextTick()
    if (step.value !== requestedStep) return
  }
  if (isSubmitting.value || submitted.value || step.value === 'offline') return
  if (isReview.value) {
    await submitOnline()
    return
  }
  attempted.value = true
  if (stepError(step.value)) return
  step.value = steps.value[currentIndex.value + 1].id
}

const activeType = computed(() => proposalTypes.find(({ value }) => value === proposalType.value))
const summaryRows = computed(() => {
  if (proposalType.value === 'online') {
    return [
      { label: t('campaign.regions'), countries: selectedRegions.value },
      { label: t('campaign.platforms'), value: selectedPlatforms.value.map((name) => translateOption('sns', name)).join(' · ') },
      { label: t('campaign.budget'), value: budget.value },
    ]
  }
  if (proposalType.value !== 'offline') return []

  const { region, availabilityMonths, guaranteeMin, guaranteeMax, expectedAttendance, entourage } = offlineDraft.value
  const range = guaranteeMin !== '' && guaranteeMax !== '' ? `US$${guaranteeMin} – US$${guaranteeMax}` : ''
  return [
    { label: t('campaign.regions'), countries: region },
    { label: t('campaign.availability_months', 'Available months'), value: availabilityMonths.join(' · ') },
    { label: t('campaign.guarantee', 'Guarantee'), value: range },
    { label: t('campaign.expected_attendance', 'Expected attendance'), value: expectedAttendance },
    { label: t('campaign.entourage', 'Entourage'), value: entourage },
  ]
})

const restoreDraft = (record) => {
  const allowedRegions = new Set(Object.values(campaignRegions).flat())
  const restoreRegions = (value) => [...new Set(draftList(value).map(normalizeRegionName))]
    .filter((name) => allowedRegions.has(name))
  selectedRegions.value = restoreRegions(record.region)
  selectedPlatforms.value = draftList(record.platform).filter((name) => platforms.some((platform) => platform.name === name))
  budget.value = budgetOptions.includes(record.budget) ? record.budget : null
  post.value = {
    title: draftText(record.info?.title),
    description: draftText(record.info?.description),
    hashtag: draftList(record.info?.hashtag),
    url: draftText(record.info?.url),
  }
  hashtagInput.value = draftText(record.hashtagInput)

  const details = record.offline ?? {}
  offlineDraft.value = {
    region: restoreRegions(details.region),
    monthInput: draftText(details.monthInput),
    availabilityMonths: draftList(details.availabilityMonths),
    guaranteeMin: draftNumber(details.guaranteeMin),
    guaranteeMax: draftNumber(details.guaranteeMax),
    expectedAttendance: draftNumber(details.expectedAttendance),
    entourage: draftNumber(details.entourage),
  }
}

watch([storageScope, followedArtists, isSubmitting], ([scope, artists, busy], [previousScope] = []) => {
  if (scope !== previousScope) {
    loadedDraftKey = ''
    draftStatus.value = ''
    const active = scope ? readDraft(`${scope}:active`) : {}
    resumeArtistId = draftText(active.artistId)
    resumeFromStorage = Boolean(resumeArtistId)
    proposalType.value = proposalTypes.some(({ value }) => value === active.proposalType) ? active.proposalType : null
    selectedArtist.value = null
    submitted.value = false
    submitError.value = ''
    step.value = 'artist'
    restoreDraft({})
  }

  if (busy || submitted.value) return
  const currentId = selectedArtist.value?.id ?? resumeArtistId
  const matchingArtist = artists.find((artist) => artist.id === currentId)
  if (artists.length && resumeFromStorage && !matchingArtist) {
    resumeFromStorage = false
    proposalType.value = null
  }
  selectedArtist.value = matchingArtist ?? artists[0] ?? null
  if (!selectedArtist.value) step.value = 'artist'
}, { immediate: true })

watch(draftKey, (key, previousKey) => {
  loadedDraftKey = ''
  if (draftStatus.value !== 'unavailable') draftStatus.value = ''
  if (!key) {
    if (previousKey) restoreDraft({})
    return
  }

  const record = readDraft(key)
  restoreDraft(record)
  if (resumeFromStorage) {
    const savedIndex = steps.value.findIndex(({ id }) => id === record.step)
    if (savedIndex > 0) {
      const earlierSteps = steps.value.slice(0, savedIndex)
      step.value = earlierSteps.find(({ id }) => stepError(id))?.id ?? record.step
    }
    resumeFromStorage = false
    resumeArtistId = null
  }
  if (record.step && draftStatus.value !== 'unavailable') draftStatus.value = 'restored'
  loadedDraftKey = key
  storeDraft(`${storageScope.value}:active`, {
    artistId: selectedArtist.value.id,
    proposalType: proposalType.value,
  })
}, { immediate: true })

watch(
  [step, selectedRegions, selectedPlatforms, budget, post, hashtagInput, offlineDraft],
  () => {
    const key = draftKey.value
    if (!key || key !== loadedDraftKey || submitted.value) return

    const record = proposalType.value === 'offline'
      ? { step: step.value, offline: offlineDraft.value }
      : {
          step: step.value,
          region: selectedRegions.value,
          platform: selectedPlatforms.value,
          budget: budget.value,
          info: post.value,
          hashtagInput: hashtagInput.value,
        }
    if (storeDraft(key, record)) draftStatus.value = 'saved'
  },
  { deep: true, flush: 'sync' },
)

</script>

<template>
  <div class="proposal-page">
    <div class="proposal-shell">
      <header class="proposal-header">
        <v-btn
          to="/campaign/posts"
          :disabled="isSubmitting"
          prepend-icon="mdi-arrow-left"
          variant="text"
          class="proposal-back text-none"
        >
          {{ t('campaign.back_to_proposals', 'Back to proposals') }}
        </v-btn>
        <h1>{{ t('menu.campaign_propose', 'Propose Campaign') }}</h1>
        <p v-if="draftStatus && !submitted" class="draft-status" role="status">
          <v-icon :icon="draftStatus === 'unavailable' ? 'mdi-alert-outline' : 'mdi-content-save-outline'" size="18" aria-hidden="true" />
          <span v-if="draftStatus === 'unavailable'">{{ t('campaign.draft_unavailable', 'This browser cannot save the draft.') }}</span>
          <span v-else-if="draftStatus === 'restored'">{{ t('campaign.draft_restored', 'Draft restored from this device.') }}</span>
          <span v-else>{{ t('campaign.draft_saved', 'Draft saved on this device.') }}</span>
        </p>
      </header>

      <nav v-if="proposalType && !submitted" class="proposal-progress" :aria-label="t('campaign.proposal_progress', 'Proposal progress')">
        <p class="progress-mobile">
          {{ t('campaign.step_count', { current: currentIndex + 1, total: steps.length }, 'Step {current} of {total}') }}
        </p>
        <ol>
          <li v-for="(item, index) in steps" :key="item.id">
            <button
              type="button"
              class="progress-step"
              :class="{ 'progress-step--active': index === currentIndex }"
              :aria-current="index === currentIndex ? 'step' : undefined"
              :disabled="index >= currentIndex || isSubmitting"
              @click="goBack(index)"
            >
              <span class="progress-marker" aria-hidden="true">
                <v-icon v-if="index < currentIndex" icon="mdi-check" size="16" />
                <span v-else>{{ index + 1 }}</span>
              </span>
              <span>{{ stepTitle(item) }}</span>
            </button>
          </li>
        </ol>
      </nav>

      <div class="proposal-grid" :class="{ 'proposal-grid--single': isReview || submitted }">
        <section class="proposal-panel" aria-labelledby="proposal-step-heading">
          <header class="panel-heading">
            <span class="heading-icon" aria-hidden="true">
              <v-icon :icon="submitted ? 'mdi-check' : currentStep.icon" size="22" />
            </span>
            <h2 id="proposal-step-heading" ref="stepHeading" tabindex="-1">
              {{ submitted ? t('campaign.proposal_submitted', 'Proposal submitted') : stepTitle(currentStep) }}
            </h2>
          </header>

          <div v-if="submitted" class="panel-body">
            <v-btn to="/campaign/posts" color="indigo-darken-2" class="text-none">
              {{ t('campaign.back_to_proposals', 'Back to proposals') }}
            </v-btn>
          </div>

          <form v-else-if="step !== 'offline'" novalidate @submit.prevent="advance">
            <div class="panel-body">
              <template v-if="step === 'artist'">
                <v-select
                  v-model="selectedArtist"
                  :items="followedArtists"
                  item-title="english_name"
                  item-value="id"
                  :item-props="artistOptionProps"
                  :label="t('campaign.artist')"
                  :no-data-text="t('campaign.no_followed_artists', 'No followed artists yet. Follow an artist to start a proposal.')"
                  :disabled="isSubmitting"
                  variant="outlined"
                  hide-details="auto"
                  return-object
                >
                  <template #selection>
                    <div v-if="selectedArtist" class="artist-identity">
                      <v-avatar
                        size="36"
                        :image="selectedArtist.image || undefined"
                        :icon="selectedArtist.image ? undefined : 'mdi-account'"
                        color="indigo-lighten-5"
                      />
                      <div class="artist-names">
                        <strong>{{ selectedArtist.english_name }}</strong>
                        <small v-if="selectedArtist.korean_name">{{ selectedArtist.korean_name }}</small>
                      </div>
                    </div>
                  </template>
                </v-select>

                <v-alert v-if="!followedArtists.length" type="info" variant="tonal" class="mt-4">
                  {{ t('campaign.no_followed_artists', 'No followed artists yet. Follow an artist to start a proposal.') }}
                </v-alert>

                <fieldset v-if="selectedArtist" class="choice-fieldset type-fieldset" :disabled="isSubmitting">
                  <legend>{{ t('campaign.proposal_type', 'Proposal type') }}</legend>
                  <div class="type-grid">
                    <label v-for="option in proposalTypes" :key="option.value" class="proposal-choice">
                      <input v-model="proposalType" type="radio" name="proposal-type" :value="option.value" />
                      <span class="choice-icon" aria-hidden="true"><v-icon :icon="option.icon" size="20" /></span>
                      <span class="choice-copy">
                        <strong>{{ t(`campaign.proposal_${option.value}`, option.title) }}</strong>
                        <small>{{ t(`campaign.proposal_${option.value}_description`, option.description) }}</small>
                      </span>
                    </label>
                  </div>
                </fieldset>
              </template>

              <v-select
                v-else-if="step === 'region'"
                v-model="selectedRegions"
                :items="regionOptions"
                :label="t('campaign.regions', 'Regions')"
                :error-messages="attempted && validation.region ? [validation.region] : []"
                :disabled="isSubmitting"
                variant="outlined"
                hide-details="auto"
                multiple
                chips
                closable-chips
              >
                <template #subheader="{ props: heading }">
                  <v-list-subheader :title="heading.title" />
                </template>

                <template #item="{ props: itemProps, item }">
                  <v-list-subheader v-if="item.raw?.type === 'subheader'" :title="item.title" />
                  <v-list-item v-else v-bind="itemProps" role="option">
                    <template #prepend="{ isSelected }">
                      <v-checkbox-btn
                        :model-value="isSelected"
                        :ripple="false"
                        tabindex="-1"
                        aria-hidden="true"
                        @click.prevent
                      />
                      <Campaign_RegionFlag :country="item.value" class="me-2" />
                    </template>
                  </v-list-item>
                </template>

                <template #chip="{ props: chipProps, item }">
                  <v-chip v-bind="chipProps" :text="item.title">
                    <template #prepend>
                      <Campaign_RegionFlag :country="item.value" class="me-2" />
                    </template>
                  </v-chip>
                </template>
              </v-select>

              <fieldset v-else-if="step === 'platform'" class="choice-fieldset">
                <legend class="sr-only">{{ t('campaign.select_platform') }}</legend>
                <div class="option-grid">
                  <label v-for="platform in platforms" :key="platform.name" class="proposal-choice option-choice">
                    <input v-model="selectedPlatforms" type="checkbox" :value="platform.name" />
                    <img :src="platform.icon" alt="" width="20" height="20" />
                    <span>{{ translateOption('sns', platform.name) }}</span>
                  </label>
                </div>
              </fieldset>

              <v-select
                v-else-if="step === 'budget'"
                v-model="budget"
                :items="budgetOptions"
                :label="t('campaign.enter_your_budget')"
                variant="outlined"
                hide-details="auto"
              />

              <div v-else-if="step === 'post'" class="post-fields">
                <v-text-field
                  v-model="post.title"
                  :label="t('campaign.title')"
                  :error-messages="attempted && validation.title ? [validation.title] : []"
                  variant="outlined"
                  hide-details="auto"
                />
                <v-textarea
                  v-model="post.description"
                  :label="t('campaign.description')"
                  :error-messages="attempted && validation.description ? [validation.description] : []"
                  variant="outlined"
                  rows="3"
                  auto-grow
                  hide-details="auto"
                />
                <v-combobox
                  v-model:search="hashtagInput"
                  :model-value="post.hashtag"
                  :label="t('campaign.hashtags')"
                  :hint="t('campaign.hashtag_hint', 'Press Enter to add a hashtag.')"
                  :error-messages="attempted && validation.hashtag ? [validation.hashtag] : []"
                  :return-object="false"
                  variant="outlined"
                  multiple
                  chips
                  closable-chips
                  persistent-hint
                  @update:model-value="setHashtags"
                />
                <v-text-field
                  v-model="post.url"
                  :label="t('campaign.url_optional', 'Link (optional)')"
                  :error-messages="attempted && validation.url ? [validation.url] : []"
                  prepend-inner-icon="mdi-link"
                  variant="outlined"
                  hide-details="auto"
                />
              </div>

              <div v-else-if="isReview" class="review-details">
                <dl>
                  <div>
                    <dt>{{ t('campaign.artist') }}</dt>
                    <dd>{{ selectedArtist?.english_name }} <span v-if="selectedArtist?.korean_name">· {{ selectedArtist.korean_name }}</span></dd>
                  </div>
                  <div v-for="row in summaryRows" :key="row.label">
                    <dt>{{ row.label }}</dt>
                    <dd v-if="row.countries" class="summary-regions">
                      <span v-for="country in row.countries" :key="country">
                        <Campaign_RegionFlag :country="country" />
                        {{ translateOption('country', country) }}
                      </span>
                    </dd>
                    <dd v-else>{{ row.value }}</dd>
                  </div>
                  <div>
                    <dt>{{ t('campaign.title') }}</dt>
                    <dd>{{ post.title }}</dd>
                  </div>
                  <div>
                    <dt>{{ t('campaign.description') }}</dt>
                    <dd class="preserve-lines">{{ post.description }}</dd>
                  </div>
                  <div>
                    <dt>{{ t('campaign.hashtags') }}</dt>
                    <dd>{{ post.hashtag.join(' · ') }}</dd>
                  </div>
                  <div v-if="normalizedUrl">
                    <dt>{{ t('campaign.url') }}</dt>
                    <dd><a :href="normalizedUrl" target="_blank" rel="noopener noreferrer">{{ normalizedUrl }}</a></dd>
                  </div>
                </dl>
              </div>

              <v-alert
                v-if="attempted && step !== 'post' && step !== 'region' && stepError(step)"
                type="warning"
                variant="tonal"
                class="mt-4"
              >
                {{ stepError(step) }}
              </v-alert>
              <v-alert v-if="isReview && submitError" type="error" variant="tonal" class="mt-4">
                {{ submitError }}
              </v-alert>
            </div>

            <footer class="panel-actions">
              <v-btn
                v-if="currentIndex > 0"
                type="button"
                variant="outlined"
                class="text-none"
                :disabled="isSubmitting"
                @click="goBack()"
              >
                {{ t('campaign.previous') }}
              </v-btn>
              <v-btn
                type="submit"
                color="indigo-darken-2"
                class="action-primary text-none"
                :append-icon="isReview ? undefined : 'mdi-arrow-right'"
                :loading="onlineSubmitting"
                :disabled="isSubmitting || !followedArtists.length"
              >
                {{ isReview ? t('campaign.submit') : t('campaign.next') }}
              </v-btn>
            </footer>
          </form>

          <div v-if="!submitted && step === 'offline' && selectedArtist" class="panel-body">
            <Campaign_OfflineProposalForm
              v-model="offlineDraft"
              :region-groups="campaignRegions"
              :artist-id="selectedArtist.id"
              @back="goBack()"
              @submitting="offlineSubmitting = $event"
              @submitted="returnToProposals"
            />
          </div>
        </section>

        <aside v-if="!isReview && !submitted" class="proposal-summary" aria-labelledby="proposal-summary-heading">
          <h2 id="proposal-summary-heading">{{ t('campaign.summary', 'Proposal summary') }}</h2>
          <div v-if="selectedArtist" class="artist-identity summary-artist">
            <v-avatar
              size="40"
              :image="selectedArtist.image || undefined"
              :icon="selectedArtist.image ? undefined : 'mdi-account'"
              color="indigo-lighten-5"
            />
            <div class="artist-names">
              <strong>{{ selectedArtist.english_name }}</strong>
              <small v-if="selectedArtist.korean_name">{{ selectedArtist.korean_name }}</small>
            </div>
          </div>
          <p v-else class="summary-placeholder">{{ t('campaign.select_artist') }}</p>

          <dl v-if="activeType">
            <div>
              <dt>{{ t('campaign.proposal_type', 'Proposal type') }}</dt>
              <dd>{{ t(`campaign.proposal_${activeType.value}`, activeType.title) }}</dd>
            </div>
            <div v-for="row in summaryRows.filter(({ countries, value }) => countries ? countries.length : value !== '' && value != null)" :key="row.label">
              <dt>{{ row.label }}</dt>
              <dd v-if="row.countries" class="summary-regions">
                <span v-for="country in row.countries" :key="country">
                  <Campaign_RegionFlag :country="country" />
                  {{ translateOption('country', country) }}
                </span>
              </dd>
              <dd v-else>{{ row.value }}</dd>
            </div>
          </dl>
        </aside>
      </div>
    </div>
  </div>
</template>

<style scoped>
.proposal-page {
  --proposal-border: rgba(var(--v-theme-on-surface), 0.12);
  --proposal-muted: rgba(var(--v-theme-on-surface), 0.72);
  --proposal-accent: #4f46e5;
  --proposal-tint: rgba(99, 102, 241, 0.11);
  min-height: 100%;
  padding: clamp(1rem, 3vw, 2.75rem);
  background: rgb(var(--v-theme-background));
  color: rgb(var(--v-theme-on-background));
}

.proposal-shell {
  max-width: 72rem;
  margin-inline: auto;
}

.proposal-header {
  margin-bottom: 1.5rem;
}

.proposal-back {
  margin-inline-start: -0.65rem;
  color: var(--proposal-muted);
}

.proposal-header h1 {
  margin-top: 0.5rem;
  font-size: clamp(1.8rem, 4vw, 2.8rem);
  font-weight: 750;
  line-height: 1.15;
  letter-spacing: -0.035em;
}

.draft-status {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  margin-top: 0.75rem;
  color: var(--proposal-muted);
  font-size: 0.875rem;
}

.progress-mobile {
  display: none;
}

.proposal-progress {
  margin-bottom: 1.25rem;
}

.proposal-progress ol {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(8rem, 1fr));
  gap: 0.5rem;
  padding: 0;
  margin: 0;
  list-style: none;
}

.progress-step {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  width: 100%;
  height: 100%;
  min-height: 2.9rem;
  padding: 0.45rem 0.55rem;
  border: 1px solid transparent;
  border-radius: 0.75rem;
  color: var(--proposal-muted);
  font-size: 0.8125rem;
  text-align: start;
}

.progress-step:not(:disabled):hover,
.progress-step--active {
  border-color: var(--proposal-border);
  background: var(--proposal-tint);
  color: rgb(var(--v-theme-on-surface));
}

.progress-step:focus-visible,
.proposal-choice:focus-within {
  outline: 2px solid var(--proposal-accent);
  outline-offset: 2px;
}

.progress-marker,
.heading-icon,
.choice-icon {
  display: inline-grid;
  flex-shrink: 0;
  place-items: center;
  background: var(--proposal-tint);
}

.progress-marker {
  width: 1.55rem;
  height: 1.55rem;
  border-radius: 50%;
  font-weight: 650;
}

.progress-step--active .progress-marker {
  background: var(--proposal-accent);
  color: #fff;
}

.proposal-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(14rem, 0.42fr);
  align-items: start;
  gap: 1.25rem;
}

.proposal-grid--single {
  grid-template-columns: minmax(0, 51rem);
}

.proposal-panel,
.proposal-summary {
  min-width: 0;
  border: 1px solid var(--proposal-border);
  border-radius: 1.25rem;
  background: rgb(var(--v-theme-surface));
  color: rgb(var(--v-theme-on-surface));
  box-shadow: 0 2px 10px rgba(15, 23, 42, 0.06);
}

.panel-heading,
.panel-body,
.panel-actions,
.proposal-summary {
  padding: clamp(1rem, 2.6vw, 1.75rem);
}

.panel-heading {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  border-bottom: 1px solid var(--proposal-border);
}

.heading-icon {
  width: 2.65rem;
  height: 2.65rem;
  border-radius: 0.85rem;
}

.panel-heading h2,
.proposal-summary h2 {
  margin: 0;
  font-size: 1.175rem;
  font-weight: 720;
}

.panel-heading h2:focus {
  outline: none;
}

.panel-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  border-top: 1px solid var(--proposal-border);
}

.action-primary {
  margin-inline-start: auto;
}

.artist-identity,
.proposal-choice {
  display: flex;
  align-items: center;
  gap: 0.7rem;
  min-width: 0;
}

.artist-identity {
  padding-block: 0.15rem;
}

.artist-names,
.choice-copy {
  display: grid;
  min-width: 0;
  line-height: 1.25;
  overflow-wrap: anywhere;
}

.artist-names small,
.choice-copy small,
.summary-placeholder {
  margin-top: 0.25rem;
  color: var(--proposal-muted);
}

.choice-fieldset {
  min-width: 0;
  padding: 0;
  border: 0;
  margin: 0;
}

.choice-fieldset legend {
  margin-bottom: 0.55rem;
  font-weight: 650;
}

.type-fieldset {
  margin-top: 1.4rem;
}

.type-grid,
.option-grid,
.post-fields {
  display: grid;
  gap: 0.75rem;
}

.type-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.option-grid {
  grid-template-columns: repeat(auto-fit, minmax(min(9rem, 100%), 1fr));
}

.proposal-choice {
  min-height: 3rem;
  padding: 0.75rem;
  border: 1px solid var(--proposal-border);
  border-radius: 0.85rem;
  cursor: pointer;
}

.proposal-choice:hover,
.proposal-choice:has(input:checked) {
  background: var(--proposal-tint);
}

.proposal-choice:has(input:checked) {
  border-color: var(--proposal-accent);
}

.proposal-choice input {
  flex: none;
  width: 1rem;
  height: 1rem;
  margin: 0;
  accent-color: var(--proposal-accent);
}

.choice-icon {
  width: 1.85rem;
  height: 1.85rem;
  border-radius: 0.55rem;
}

.summary-artist {
  margin-top: 1rem;
}

.proposal-summary dl {
  margin-top: 1rem;
}

.proposal-summary dl > div,
.review-details dl > div {
  padding-block: 0.75rem;
  border-top: 1px solid var(--proposal-border);
}

.review-details dl > div:first-child {
  padding-top: 0;
  border: 0;
}

.proposal-summary dt,
.review-details dt {
  color: var(--proposal-muted);
  font-size: 0.85rem;
}

.proposal-summary dd,
.review-details dd {
  margin: 0.2rem 0 0;
  overflow-wrap: anywhere;
}

.summary-regions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem 0.8rem;
}

.summary-regions > span {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
}

.preserve-lines {
  white-space: pre-wrap;
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  clip-path: inset(50%);
  white-space: nowrap;
  overflow: hidden;
}

@media (max-width: 760px) {
  .proposal-progress ol {
    display: none;
  }

  .progress-mobile {
    display: block;
    width: fit-content;
    margin: 0;
    padding: 0.45rem 0.75rem;
    border-radius: 0.75rem;
    background: var(--proposal-tint);
    font-size: 0.875rem;
    font-weight: 650;
  }

  .proposal-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 510px) {
  .type-grid {
    grid-template-columns: minmax(0, 1fr);
  }

  .panel-actions > .v-btn {
    min-height: 44px;
  }

  .action-primary {
    flex: 1;
    margin-inline-start: 0;
  }

  .proposal-panel :deep(.v-field__input) {
    font-size: 1rem;
  }
}
@media (max-width: 360px) {
  .panel-actions > .v-btn {
    flex: 1 1 100%;
  }
}
</style>
