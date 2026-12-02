<script setup>
import { useRoute } from 'vue-router'

defineProps({
  profile: Object,
})

const route = useRoute()

const platforms = [
  { name: 'Instagram', label: 'sns.instagram' },
  { name: 'Youtube', label: 'sns.youtube' },
  { name: 'TikTok', label: 'sns.tiktok' },
  { name: 'Bilibili', label: 'sns.bilibili' },
  { name: 'Weibo', label: 'sns.weibo' },
]
</script>

<template>
  <div>
    <v-tabs
      :model-value="route.name"
      class="mb-4"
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

    <router-view :profile="profile" />
  </div>
</template>