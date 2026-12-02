<script setup>
import { nextTick, ref } from 'vue'
import axios from '@/axios'
import { regions } from '@/libs/utils'

const props = defineProps({
  artistId: { type: [String, Number], required: true },
  modelValue: { type: Object, required: true },
})

const emit = defineEmits(['update:modelValue', 'back', 'submitting', 'submitted', 'submit-error'])
const form = ref(null)
const submitting = ref(false)
const countries = [...new Set(Object.values(regions).flat())]
const currencies = ['USD', 'TWD', 'HKD', 'CNY', 'KRW', 'JPY']
const today = new Date()

const months = Array.from({ length: 12 }, (_, offset) => {
  const date = new Date(today.getFullYear(), today.getMonth() + offset, 1)
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}`
})

const updateField = (field, value) => {
  emit('update:modelValue', { ...props.modelValue, [field]: value })
}

const isAmount = (value) =>
  value != null && String(value).trim() !== '' && Number.isFinite(Number(value)) && Number(value) >= 0

const isCount = (value) => Number.isSafeInteger(Number(value)) && Number(value) >= 1

const rules = {
  region: [value => Boolean(value?.length) || 'Select at least one region.'],
  months: [value => Boolean(value?.length) || 'Select at least one available month.'],
  currency: [value => currencies.includes(value) || 'Select a currency.'],
  minimum: [value => isAmount(value) || 'Enter a valid minimum of zero or more.'],
  maximum: [
    value => isAmount(value) || 'Enter a valid maximum of zero or more.',
    value => !isAmount(props.modelValue.guaranteeMin)
      || Number(value) >= Number(props.modelValue.guaranteeMin)
      || 'The maximum must be at least the minimum.',
  ],
  count: [value => isCount(value) || 'Enter a whole number of 1 or more.'],
}

const submit = async (submitEvent) => {
  if (submitting.value || !props.artistId) return

  submitting.value = true
  emit('submitting', true)

  try {
    const { valid } = await submitEvent
    if (!valid) return

    const draft = props.modelValue
    await axios.post('/campaign/v1/offline-proposals', {
      artist_id: props.artistId,
      region: draft.region,
      availability_months: [...draft.availabilityMonths].sort(),
      guarantee: {
        currency: draft.currency,
        min: Number(draft.guaranteeMin),
        max: Number(draft.guaranteeMax),
      },
      expected_attendance: Number(draft.expectedAttendance),
      travel_party_size: Number(draft.travelPartySize),
    })

    emit('submitted')
    await nextTick()
    form.value?.resetValidation()
  } catch (error) {
    emit('submit-error', error.response?.status)
  } finally {
    submitting.value = false
    emit('submitting', false)
  }
}
</script>

<template>
  <v-form
    ref="form"
    :readonly="submitting"
    class="mx-auto max-w-screen-md"
    @submit.prevent="submit"
  >
    <v-row>
      <v-col cols="12" md="6">
        <v-select
          :model-value="modelValue.region"
          :items="countries"
          :item-title="country => $t('country.' + country.toLowerCase().replace(/\s+/g, '_'))"
          :rules="rules.region"
          :label="$t('campaign.select_region')"
          variant="outlined"
          multiple
          chips
          closable-chips
          @update:model-value="updateField('region', $event)"
        />
      </v-col>
      <v-col cols="12" md="6">
        <v-select
          :model-value="modelValue.availabilityMonths"
          :items="months"
          :rules="rules.months"
          label="Available months"
          variant="outlined"
          multiple
          chips
          closable-chips
          @update:model-value="updateField('availabilityMonths', $event)"
        />
      </v-col>
    </v-row>

    <fieldset class="border-0 pa-0">
      <legend class="mb-2 font-medium">Guarantee range</legend>
      <v-row>
        <v-col cols="12" md="4">
          <v-select
            :model-value="modelValue.currency"
            :items="currencies"
            :rules="rules.currency"
            label="Currency"
            variant="outlined"
            @update:model-value="updateField('currency', $event)"
          />
        </v-col>
        <v-col cols="12" md="4">
          <v-text-field
            :model-value="modelValue.guaranteeMin"
            :rules="rules.minimum"
            label="Minimum guarantee"
            type="number"
            min="0"
            step="any"
            variant="outlined"
            @update:model-value="updateField('guaranteeMin', $event)"
          />
        </v-col>
        <v-col cols="12" md="4">
          <v-text-field
            :model-value="modelValue.guaranteeMax"
            :rules="rules.maximum"
            label="Maximum guarantee"
            type="number"
            min="0"
            step="any"
            variant="outlined"
            @update:model-value="updateField('guaranteeMax', $event)"
          />
        </v-col>
      </v-row>
    </fieldset>

    <v-row>
      <v-col cols="12" md="6">
        <v-text-field
          :model-value="modelValue.expectedAttendance"
          :rules="rules.count"
          label="Expected total attendance"
          hint="Total across all planned sessions"
          persistent-hint
          type="number"
          min="1"
          step="1"
          variant="outlined"
          @update:model-value="updateField('expectedAttendance', $event)"
        />
      </v-col>
      <v-col cols="12" md="6">
        <v-text-field
          :model-value="modelValue.travelPartySize"
          :rules="rules.count"
          label="Travel party size (including artist)"
          type="number"
          min="1"
          step="1"
          variant="outlined"
          @update:model-value="updateField('travelPartySize', $event)"
        />
      </v-col>
    </v-row>

    <div class="my-5 flex flex-wrap justify-center gap-4">
      <v-btn
        type="button"
        variant="outlined"
        color="black"
        class="text-none rounded-pill"
        :disabled="submitting"
        @click="$emit('back')"
      >
        {{ $t('campaign.previous') }}
      </v-btn>
      <v-btn
        type="submit"
        color="black"
        class="text-none rounded-pill text-white"
        :disabled="!artistId || submitting"
        :loading="submitting"
      >
        {{ $t('campaign.submit') }}
      </v-btn>
    </div>
  </v-form>
</template>
