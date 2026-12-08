<script setup>
import { useRoute } from 'vue-router'
import { useDisplay } from 'vuetify'

defineProps({
  profile: Object,
})

const route = useRoute()
const { mdAndUp } = useDisplay()
</script>

<template>
  <div>
    <div class="mb-4" :class="{ 'works-tabs--sticky': !mdAndUp }">
      <v-tabs
        :model-value="route.meta.WorksTab ?? route.meta.worksTab"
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
    </div>

    <router-view :profile="profile" />
  </div>
</template>

<style scoped>
.works-tabs--sticky {
  position: sticky;
  inset-block-start: var(--v-layout-top, 0px);
  z-index: 2;
  background-color: rgb(var(--v-theme-surface));
}
</style>
