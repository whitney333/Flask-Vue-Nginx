<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  country: { type: String, required: true },
})

const countryCodes = {
  Australia: 'au',
  Brazil: 'br',
  Canada: 'ca',
  France: 'fr',
  Germany: 'de',
  'Hong Kong': 'hk',
  India: 'in',
  Indonesia: 'id',
  Italy: 'it',
  Japan: 'jp',
  Macau: 'mo',
  'Mainland China': 'cn',
  Malaysia: 'my',
  Mexico: 'mx',
  Philippines: 'ph',
  Singapore: 'sg',
  'South Korea': 'kr',
  Spain: 'es',
  Taiwan: 'tw',
  Thailand: 'th',
  'United Kingdom': 'gb',
  'United States': 'us',
  Vietnam: 'vn',
}

const flagSrc = computed(() => {
  const code = countryCodes[props.country]
  return code ? `https://flagcdn.com/16x12/${code}.png` : ''
})
const failedSrc = ref('')
</script>

<template>
  <img
    v-if="flagSrc && failedSrc !== flagSrc"
    :src="flagSrc"
    alt=""
    width="16"
    height="12"
    class="region-flag"
    @error="failedSrc = flagSrc"
  />
  <v-icon
    v-else
    icon="mdi-earth"
    size="16"
    class="region-flag-fallback"
    aria-hidden="true"
  />
</template>

<style scoped>
.region-flag,
.region-flag-fallback {
  flex-shrink: 0;
}

.region-flag {
  border-radius: 2px;
  object-fit: cover;
}
</style>
