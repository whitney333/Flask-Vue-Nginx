<script setup>
import { useRoute } from 'vue-router'
import { useDisplay } from 'vuetify'

defineProps({
  profile: Object,
})

const route = useRoute()
const { mdAndUp } = useDisplay()

const platforms = [
  { name: 'Instagram', label: 'sns.instagram' },
  { name: 'Youtube', label: 'sns.youtube' },
  { name: 'TikTok', label: 'sns.tiktok' },
  { name: 'Bilibili', label: 'sns.bilibili' },
  { name: 'Weibo', label: 'sns.weibo' },
  { name: 'Rednote', label: 'sns.rednote' },
]
</script>

<template>
  <div>
    <div class="mb-4" :class="{ 'sns-tabs--sticky': !mdAndUp }">
      <v-tabs
        :model-value="route.name"
        color="indigo"
        show-arrows
      >
        <v-tab
          v-for="platform in platforms"
          :key="platform.name"
          :value="platform.name"
          :to="{ name: platform.name }"
        >
          {{ $t(platform.label) }}
        </v-tab>
      </v-tabs>
    </div>

    <router-view :profile="profile" />
  </div>
</template>

<style scoped>
.sns-tabs--sticky {
  position: sticky;
  inset-block-start: var(--v-layout-top, 0px);
  z-index: 2;
  background-color: rgb(var(--v-theme-surface));
}
</style>
