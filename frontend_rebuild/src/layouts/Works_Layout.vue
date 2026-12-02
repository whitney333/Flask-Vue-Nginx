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
      :model-value="route.meta.WorksTab"
      class="mb-4"
      color="indigo"
      show-arrows
    >
      <v-tab value="music" :to="{ name: 'Works Music' }">
        {{ $t('menu.music') }}
      </v-tab>

      <v-tab value="drama" :to="{ name: 'Works Drama' }">
        {{ $t('menu.dramas') }}
      </v-tab>

    </v-tabs>

    <router-view :profile="profile" />
  </div>
</template>
