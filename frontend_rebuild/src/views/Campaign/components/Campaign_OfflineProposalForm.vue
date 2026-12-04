<script setup>
import { computed, nextTick, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import axios from '@/axios'
import { regions } from '@/libs/utils'
import Campaign_RegionFlag from './Campaign_RegionFlag.vue'

const props = defineProps({
  artistId: { type: String, required: true },
  modelValue: { type: Object, required: true },
  regionGroups: { type: Object, default: () => regions },
})
const emit = defineEmits(['update:modelValue', 'back', 'submitting', 'submitted'])
const { t } = useI18n({ useScope: 'global' })

const regionLabel = (name) => t(`country.${name.toLowerCase().replace(/\s+/g, '_')}`, name)

const regionOptions = computed(() => Object.entries(props.regionGroups).flatMap(([group, countries]) => [
  {
    value: `region-heading:${group}`,
    title: regionLabel(group),
    type: 'subheader',
    props: { disabled: true },
  },
  ...countries.map((name) => ({ value: name, title: regionLabel(name) })),
]))

const MIN_ENTOURAGE = 1
const currentUtcMonth = () => new Date().toISOString().slice(0, 7)
const minimumMonth = ref(currentUtcMonth())
const refreshMinimumMonth = () => { minimumMonth.value = currentUtcMonth() }

const regionField = ref(null)
const monthPicker = ref(null)
const monthIssue = ref(null)
const submitError = ref(null)

const monthMessages = {
  format: ['campaign.month_format_invalid', 'Choose a month in YYYY-MM format.'],
  tooEarly: ['campaign.month_too_early', 'Choose this month or a future month (UTC).'],
  required: ['campaign.month_required', 'Choose at least one available month.'],
}

const monthError = computed(() => {
  if (!monthIssue.value) return ''
  const { code, month } = monthIssue.value
  const message = t(...monthMessages[code])
  return month === undefined
    ? message
    : t('campaign.month_invalid_detail', { month, message }, '{month}: {message}')
})
const submitting = ref(false)

const updateDraft = (values) => emit('update:modelValue', { ...props.modelValue, ...values })

const selectedRegions = computed({
  get: () => props.modelValue.region ?? [],
  set: (value) => updateDraft({ region: value ?? [] }),
})

const monthInput = computed({
  get: () => props.modelValue.monthInput ?? '',
  set: (value) => {
    monthIssue.value = null
    updateDraft({ monthInput: value ?? '' })
  },
})

const validateMonth = (month) => {
  if (!/^[0-9]{4}-(0[1-9]|1[0-2])$/.test(month) || month.startsWith('0000-')) {
    return 'format'
  }
  if (month < minimumMonth.value) return 'tooEarly'
  return ''
}

const addMonth = () => {
  refreshMinimumMonth()
  const month = monthInput.value.trim()
  const problem = validateMonth(month)
  monthIssue.value = problem ? { code: problem } : null
  if (problem) return

  updateDraft({
    monthInput: '',
    availabilityMonths: [...new Set([...props.modelValue.availabilityMonths, month])].sort(),
  })
}

const removeMonth = (month) => {
  monthIssue.value = null
  updateDraft({ availabilityMonths: props.modelValue.availabilityMonths.filter((item) => item !== month) })
}

const isWholeNumber = (value, minimum = 0) =>
  value != null && String(value).trim() !== ''
  && Number.isSafeInteger(Number(value)) && Number(value) >= minimum

const sliderValue = computed(() => {
  const { guaranteeMin, guaranteeMax } = props.modelValue
  const min = isWholeNumber(guaranteeMin) ? Number(guaranteeMin) : 0
  const max = isWholeNumber(guaranteeMax) ? Number(guaranteeMax) : min
  return [Math.min(min, max), Math.max(min, max)]
})

// Keep the initial track usable; entering a larger amount extends it.
const sliderMax = computed(() => Math.max(1000000, sliderValue.value[1]))
const updateGuarantee = ([guaranteeMin, guaranteeMax]) => updateDraft({ guaranteeMin, guaranteeMax })

const rules = {
  region: (value) => value.length > 0 || t('campaign.region_required', 'Select at least one market.'),
  amount: (value) => isWholeNumber(value) || t('campaign.guarantee_invalid_amount', 'Enter a whole USD amount of 0 or more.'),
  upperAmount: (value) => !isWholeNumber(props.modelValue.guaranteeMin)
    || Number(value) >= Number(props.modelValue.guaranteeMin)
    || t('campaign.guarantee_invalid_range', 'Maximum must be at least the minimum.'),
  attendance: (value) => isWholeNumber(value, 1) || t('campaign.attendance_minimum', 'Enter at least one attendee.'),
  entourage: (value) => isWholeNumber(value, MIN_ENTOURAGE) || t('campaign.entourage_minimum', 'Enter at least one person, including the artist.'),
}

const submit = async (submitEvent) => {
  if (submitting.value || !props.artistId) return

  submitting.value = true
  emit('submitting', true)
  monthIssue.value = null
  submitError.value = null

  try {
    const { valid } = await submitEvent
    const draft = props.modelValue
    if (!selectedRegions.value.length) {
      await nextTick()
      regionField.value?.focus()
      return
    }

    refreshMinimumMonth()
    const pendingMonth = monthInput.value.trim()
    const months = [...new Set(pendingMonth ? [...draft.availabilityMonths, pendingMonth] : draft.availabilityMonths)].sort()
    const invalidMonth = months.find((month) => validateMonth(month))
    if (!months.length) monthIssue.value = { code: 'required' }
    if (invalidMonth !== undefined) {
      monthIssue.value = { code: validateMonth(invalidMonth), month: invalidMonth }
    }
    if (monthError.value) {
      await nextTick()
      monthPicker.value?.focus()
      return
    }
    if (!valid) return

    await axios.post('/campaign/v1/offline-proposals', {
      artist_id: props.artistId,
      region: selectedRegions.value,
      availability_months: months.map((month) => month + '-01T00:00:00Z'),
      guarantee: { min: Number(draft.guaranteeMin), max: Number(draft.guaranteeMax) },
      expected_attendance: Number(draft.expectedAttendance),
      entourage: Number(draft.entourage),
    })
    emit('submitted')
  } catch (error) {
    const message = error.response?.data?.error
    submitError.value = typeof message === 'string' ? message.trim() : ''
  } finally {
    submitting.value = false
    emit('submitting', false)
  }
}
</script>

<template>
  <v-form class="offline-form" :disabled="submitting" @submit.prevent="submit">
    <div ref="regionField" class="mb-4" tabindex="-1">
      <v-select
        v-model="selectedRegions"
        :items="regionOptions"
        :label="t('campaign.select_region', 'Select region')"
        :rules="[rules.region]"
        variant="outlined"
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
    </div>
    <div ref="monthPicker" class="month-picker" tabindex="-1">
      <v-text-field
        v-model="monthInput"
        type="month"
        :label="t('campaign.available_month', 'Available month')"
        placeholder="YYYY-MM"
        :hint="t('campaign.available_month_hint', 'Choose this month or later (UTC). You can select more than one month.')"
        :min="minimumMonth"
        variant="outlined"
        persistent-hint
        :error-messages="monthError"
        @focus="refreshMinimumMonth"
        @keydown.enter.prevent="addMonth"
      />
      <v-btn
        type="button"
        variant="outlined"
        class="text-none"
        :disabled="submitting"
        @click="addMonth"
      >
        {{ t('campaign.add_month', 'Add month') }}
      </v-btn>
    </div>
    <div class="month-tags">
      <v-chip
        v-for="month in modelValue.availabilityMonths"
        :key="month"
        :closable="!submitting"
        :color="validateMonth(month) ? 'error' : undefined"
        :close-label="t('campaign.remove_month', { month }, 'Remove {month}')"
        @click:close="removeMonth(month)"
      >
        {{ month }}
        <span v-if="validateMonth(month)" class="ms-1">{{ t('campaign.check_month', 'Check month') }}</span>
      </v-chip>
    </div>

    <fieldset class="offline-guarantee">
      <legend class="mb-3 font-weight-medium">{{ t('campaign.guarantee_range_usd', 'Guarantee range (USD)') }}</legend>
      <v-range-slider
        :model-value="sliderValue"
        :max="sliderMax"
        :min="0"
        :step="1"
        thumb-label
        :aria-label="t('campaign.guarantee_range_usd', 'Guarantee range (USD)')"
        :disabled="submitting"
        @update:model-value="updateGuarantee"
      />
      <div class="offline-fields">
        <v-text-field
          :model-value="modelValue.guaranteeMin"
          :rules="[rules.amount]"
          :label="t('campaign.guarantee_min', 'Minimum guarantee')"
          prefix="US$"
          variant="outlined"
          type="number"
          inputmode="numeric"
          min="0"
          step="1"
          @update:model-value="updateDraft({ guaranteeMin: $event })"
        />
        <v-text-field
          :model-value="modelValue.guaranteeMax"
          :rules="[rules.amount, rules.upperAmount]"
          :label="t('campaign.guarantee_max', 'Maximum guarantee')"
          prefix="US$"
          variant="outlined"
          type="number"
          inputmode="numeric"
          min="0"
          step="1"
          @update:model-value="updateDraft({ guaranteeMax: $event })"
        />
      </div>
    </fieldset>

    <div class="offline-fields">
      <v-text-field
        :model-value="modelValue.expectedAttendance"
        :rules="[rules.attendance]"
        :label="t('campaign.expected_attendance', 'Expected attendance')"
        variant="outlined"
        type="number"
        inputmode="numeric"
        min="1"
        step="1"
        @update:model-value="updateDraft({ expectedAttendance: $event })"
      />
      <v-text-field
        :model-value="modelValue.entourage"
        :rules="[rules.entourage]"
        :label="t('campaign.entourage_including_artist', 'Entourage (including artist)')"
        variant="outlined"
        type="number"
        inputmode="numeric"
        :min="MIN_ENTOURAGE"
        step="1"
        @update:model-value="updateDraft({ entourage: $event })"
      />
    </div>

    <v-alert v-if="submitError !== null" type="error" variant="tonal" class="mb-4">
      {{ submitError || t('campaign.submit_error', 'Unable to submit. Please try again.') }}
    </v-alert>

    <div class="offline-actions">
      <v-btn
        type="button"
        variant="outlined"
        class="text-none"
        :disabled="submitting"
        @click="emit('back')"
      >
        {{ $t('campaign.previous') }}
      </v-btn>
      <v-btn
        type="submit"
        color="indigo-darken-2"
        class="text-none"
        :loading="submitting"
        :disabled="submitting || !artistId"
      >
        {{ $t('campaign.submit') }}
      </v-btn>
    </div>
  </v-form>
</template>

<style scoped>
.month-picker,
.offline-fields,
.offline-actions {
  display: grid;
  gap: 0.75rem;
}

.month-picker {
  align-items: start;
  grid-template-columns: minmax(0, 1fr) auto;
}

.month-picker > .v-btn {
  min-height: 44px;
  margin-top: 0.35rem;
}

.month-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin: 0.65rem 0 1.5rem;
}

.month-tags :deep(.v-chip),
.month-tags :deep(.v-chip__close) {
  min-height: 44px;
}

.month-tags :deep(.v-chip__close) {
  min-width: 44px;
}

.offline-guarantee {
  min-width: 0;
  margin: 0;
  padding: 0;
  border: 0;
}

.offline-fields {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.offline-actions {
  grid-template-columns: auto minmax(0, 1fr);
  margin-top: 1rem;
}

.offline-actions > .v-btn {
  min-height: 44px;
}

@media (max-width: 510px) {
  .month-picker,
  .offline-fields {
    grid-template-columns: minmax(0, 1fr);
  }

  .month-picker > .v-btn {
    margin-top: 0;
  }

  .offline-form :deep(.v-field__input) {
    font-size: 1rem;
  }
}
@media (max-width: 360px) {
  .offline-actions {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
