<script setup>
import { computed, ref } from 'vue'
import axios from '@/axios'

const props = defineProps({
  artistId: { type: String, required: true },
  modelValue: { type: Object, required: true },
})
const emit = defineEmits(['update:modelValue', 'back', 'submitting', 'submitted'])

const monthInput = ref('')
const monthError = ref('')
const submitError = ref('')
const submitting = ref(false)

const updateDraft = (values) => emit('update:modelValue', { ...props.modelValue, ...values })

const addMonth = () => {
  const month = monthInput.value
  if (!/^[0-9]{4}-(0[1-9]|1[0-2])$/.test(month || '') || month.startsWith('0000-')) {
    monthError.value = 'Choose a month in YYYY-MM format.'
    return
  }

  updateDraft({ availabilityMonths: [...new Set([...props.modelValue.availabilityMonths, month])].sort() })
  monthInput.value = ''
  monthError.value = ''
}

const removeMonth = (month) => {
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
  amount: (value) => isWholeNumber(value) || 'Enter a whole USD amount of 0 or more.',
  upperAmount: (value) => !isWholeNumber(props.modelValue.guaranteeMin)
    || Number(value) >= Number(props.modelValue.guaranteeMin)
    || 'Maximum must be at least the minimum.',
  attendance: (value) => isWholeNumber(value, 1) || 'Enter at least one attendee.',
  entourage: (value) => isWholeNumber(value, 2) || 'Enter at least two people, including the artist.',
}

const submit = async (submitEvent) => {
  if (submitting.value || !props.artistId) return

  submitting.value = true
  emit('submitting', true)
  monthError.value = ''
  submitError.value = ''

  try {
    const { valid } = await submitEvent
    const draft = props.modelValue
    if (!draft.availabilityMonths.length) monthError.value = 'Add at least one available month.'
    if (!valid || monthError.value) return

    await axios.post('/campaign/v1/offline-proposals', {
      artist_id: props.artistId,
      availability_months: draft.availabilityMonths.map((month) => month + '-01T00:00:00Z'),
      guarantee: { min: Number(draft.guaranteeMin), max: Number(draft.guaranteeMax) },
      expected_attendance: Number(draft.expectedAttendance),
      entourage: Number(draft.entourage),
    })
    emit('submitted')
  } catch (error) {
    const message = error.response?.data?.error
    submitError.value = typeof message === 'string' ? message : 'Could not submit the offline proposal. Please try again.'
  } finally {
    submitting.value = false
    emit('submitting', false)
  }
}
</script>

<template>
  <v-form class="mx-auto max-w-screen-md" :disabled="submitting" @submit.prevent="submit">
    <div class="d-flex align-start ga-3">
      <v-text-field
        v-model="monthInput"
        type="month"
        label="Available month"
        variant="outlined"
        :error-messages="monthError"
        @keydown.enter.prevent="addMonth"
      />
      <v-btn type="button" variant="outlined" class="text-none mt-2" @click="addMonth">Add month</v-btn>
    </div>
    <div class="d-flex flex-wrap ga-2 mb-5">
      <v-chip
        v-for="month in modelValue.availabilityMonths"
        :key="month"
        :closable="!submitting"
        @click:close="removeMonth(month)"
      >
        {{ month }}
      </v-chip>
    </div>

    <fieldset class="border-0 pa-0 min-w-0">
      <legend class="mb-3 font-weight-medium">Guarantee range (USD)</legend>
      <v-range-slider
        :model-value="sliderValue"
        :max="sliderMax"
        :min="0"
        :step="1"
        thumb-label
        aria-label="Guarantee range in USD"
        @update:model-value="updateGuarantee"
      />
      <v-row>
        <v-col cols="12" sm="6">
          <v-text-field
            :model-value="modelValue.guaranteeMin"
            :rules="[rules.amount]"
            label="Minimum guarantee"
            prefix="US$"
            variant="outlined"
            type="number"
            min="0"
            step="1"
            @update:model-value="updateDraft({ guaranteeMin: $event })"
          />
        </v-col>
        <v-col cols="12" sm="6">
          <v-text-field
            :model-value="modelValue.guaranteeMax"
            :rules="[rules.amount, rules.upperAmount]"
            label="Maximum guarantee"
            prefix="US$"
            variant="outlined"
            type="number"
            min="0"
            step="1"
            @update:model-value="updateDraft({ guaranteeMax: $event })"
          />
        </v-col>
      </v-row>
    </fieldset>

    <v-row>
      <v-col cols="12" sm="6">
        <v-text-field
          :model-value="modelValue.expectedAttendance"
          :rules="[rules.attendance]"
          label="Expected attendance"
          variant="outlined"
          type="number"
          min="1"
          step="1"
          @update:model-value="updateDraft({ expectedAttendance: $event })"
        />
      </v-col>
      <v-col cols="12" sm="6">
        <v-text-field
          :model-value="modelValue.entourage"
          :rules="[rules.entourage]"
          label="Entourage (including artist)"
          variant="outlined"
          type="number"
          min="2"
          step="1"
          @update:model-value="updateDraft({ entourage: $event })"
        />
      </v-col>
    </v-row>

    <v-alert v-if="submitError" type="error" variant="tonal" class="mb-4">{{ submitError }}</v-alert>

    <div class="d-flex flex-wrap justify-center ga-4 my-5">
      <v-btn
        type="button"
        variant="outlined"
        class="rounded-pill text-none"
        :disabled="submitting"
        @click="emit('back')"
      >
        {{ $t('campaign.previous') }}
      </v-btn>
      <v-btn
        type="submit"
        color="black"
        class="rounded-pill text-none"
        :loading="submitting"
        :disabled="submitting || !artistId"
      >
        {{ $t('campaign.submit') }}
      </v-btn>
    </div>
  </v-form>
</template>
