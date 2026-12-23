<script setup>
import {ref, watch, computed} from 'vue'
import {useRoute} from 'vue-router'
import {useI18n} from 'vue-i18n'
import {useDisplay} from 'vuetify'
import LangSwitcher from "@/components/LangSwitcher.vue"
import {useUserStore} from "@/stores/user.js"
import {useArtistStore} from "@/stores/artist.js"
import mishkanLogoOnDark from '@/assets/mishkan-logo-on-dark.png'
import mishkanLogoFlame from '@/assets/mishkan-logo-flame.png'

const props = defineProps({
  modelValue: Boolean
})

const emit = defineEmits(['update:modelValue'])

const opened = ref([])

const route = useRoute()
const { t } = useI18n({ useScope: 'global' })
const userStore = useUserStore()
const artistStore = useArtistStore()
const { smAndDown: isMobile, lgAndUp } = useDisplay()

const sidebarPreferenceKey = 'mishkan.sidebar.rail'
const desktopRailPreference = ref(null)

try {
  const savedPreference = localStorage.getItem(sidebarPreferenceKey)
  if (savedPreference === 'true' || savedPreference === 'false') {
    desktopRailPreference.value = savedPreference === 'true'
  }
} catch {
  // The sidebar still works when browser storage is unavailable.
}

const isRail = computed(() => !isMobile.value && (desktopRailPreference.value ?? !lgAndUp.value))
const drawer = computed({
  get: () => !isMobile.value || props.modelValue,
  set: (value) => {
    if (isMobile.value) emit('update:modelValue', value)
  },
})

const sidebarToggleLabel = computed(() => isRail.value
  ? t('menu.expand_sidebar', 'Expand sidebar')
  : t('menu.collapse_sidebar', 'Collapse sidebar')
)

function setDesktopRail(value) {
  desktopRailPreference.value = value
  try {
    localStorage.setItem(sidebarPreferenceKey, String(value))
  } catch {
    // Keep the selection in memory if the preference cannot be saved.
  }
}

function closeMobileDrawer() {
  if (isMobile.value) drawer.value = false
}

watch(isMobile, (mobile) => {
  if (!mobile && props.modelValue) emit('update:modelValue', false)
})

function openMenuGroup(key) {
  setDesktopRail(false)
  opened.value = [key]
}

function isInMenuGroup(item) {
  return route.path === item.to || route.path.startsWith(`${item.to}/`)
}

const items = ref([
  {
    key: 'dashboard',      // add only key
    title: 'menu.dashboard',
    icon: 'mdi-view-dashboard',
    to: '/dashboard',
    hasSublinks: false,
  },
  {
    key: 'sns',            // add only key
    title: 'menu.sns',
    icon: 'mdi-account-multiple',
    to: {name: 'Sns'},
    hasSublinks: false,
  },
  {
    key: 'works',
    title: 'menu.works',
    icon: 'mdi-creation',
    to: '/works',
    hasSublinks: false,
  },
  {
    key: 'campaign',
    title: 'menu.campaign',
    icon: 'mdi-comment-processing',
    to: { name: 'Campaign' },
    hasSublinks: false,
  },
  {
    key: 'trending-artists',
    title: 'menu.trending_artist',
    icon: 'mdi-trending-up',
    to: '/trending-artists',
    hasSublinks: false,
  }
])


// add key attributes to each item
watch(
    () => userStore.admin,
    (isAdmin) => {
      // find items using key
      if (isAdmin && !items.value.find(i => i.key === 'admin-manage')) {
        items.value.push({
          key: 'admin-manage',
          title: 'menu.admin_manage',
          icon: 'mdi-shield-account',
          to: '/admin',
          hasSublinks: true,
          sublinks: [
            {key: 'tenants', title: 'menu.tenants', icon: 'mdi-domain', to: '/admin/tenants'},
            {key: 'users', title: 'menu.users', icon: 'mdi-account-cog', to: '/admin/users'},
            {key: 'artists', title: 'menu.artists', icon: 'mdi-star-box', to: '/admin/artists'},
            {key: 'campaigns', title: 'menu.campaigns', icon: 'mdi-file-table-box-outline', to: '/admin/campaigns'},
            {key: 'dramas', title: 'menu.dramas', icon: 'mdi-movie-open-outline', to: '/admin/dramas'}
          ]
        })
      }
    },
    {immediate: true}
)


// ===== Artists =====
const followedArtists = computed(() => userStore.followedArtists || [])

const getArtistId = (a) =>
    a?.id || a?.artist_id || a?._id || a?.artist_objId

const getArtistImage = (a) =>
    a?.image || a?.imageURL || ''

const getArtistName = (a) =>
    a?.english_name || a?.artist_name || 'Artist'

const selectArtist = (id) => {
  if (!id) return
  artistStore.setArtistId(id)

  closeMobileDrawer()
}
</script>

<template>
  <v-navigation-drawer
    id="mishkan-navigation"
    v-model="drawer"
    app
    class="app-drawer"
    :mobile="isMobile"
    :permanent="!isMobile"
    :temporary="isMobile"
    :rail="isRail"
    :rail-width="64"
    :width="232"
    disable-resize-watcher
    color="#212121"
  >
    <div class="d-flex flex-column h-100">

      <div class="drawer-header" :class="{ 'drawer-header--rail': isRail }">
        <router-link
          to="/dashboard"
          class="drawer-brand"
          :title="t('menu.dashboard')"
          :aria-label="`Mishkan · ${t('menu.dashboard')}`"
          @click="closeMobileDrawer"
        >
          <img
            :src="isRail ? mishkanLogoFlame : mishkanLogoOnDark"
            :width="isRail ? 32 : 144"
            :height="isRail ? 32 : 48"
            alt=""
            class="drawer-logo"
          />
        </router-link>

        <v-btn
          v-if="isMobile"
          icon="mdi-close"
          size="44"
          variant="text"
          :aria-label="t('menu.close_navigation', 'Close navigation')"
          @click="closeMobileDrawer"
        />
        <v-tooltip v-else :text="sidebarToggleLabel" location="end">
          <template #activator="{ props: tooltipProps }">
            <v-btn
              v-bind="tooltipProps"
              :icon="isRail ? 'mdi-chevron-right' : 'mdi-chevron-left'"
              :aria-label="sidebarToggleLabel"
              :aria-expanded="!isRail"
              size="40"
              variant="text"
              @click="setDesktopRail(!isRail)"
            />
          </template>
        </v-tooltip>
      </div>

      <v-divider />

      <div class="drawer-content flex-grow-1">
        <v-list
            density="compact"
            nav
            :opened="opened"
            @update:opened="val => opened = val.slice(-1)"
        >
          <template v-for="item in items" :key="item.key">

            <v-tooltip
                v-if="!item.hasSublinks || isRail"
                :disabled="!isRail"
                :text="$t(item.title)"
                location="end"
            >
              <template #activator="{ props: tooltipProps }">
                <v-list-item
                    v-if="!item.hasSublinks"
                    v-bind="tooltipProps"
                    :prepend-icon="item.icon"
                    :title="$t(item.title)"
                    :aria-label="$t(item.title)"
                    :to="item.to"
                    link
                    @click="closeMobileDrawer"
                />
                <v-list-item
                    v-else
                    v-bind="tooltipProps"
                    tag="button"
                    type="button"
                    :prepend-icon="item.icon"
                    :title="$t(item.title)"
                    :aria-label="$t(item.title)"
                    :active="isInMenuGroup(item)"
                    @click="openMenuGroup(item.key)"
                />
              </template>
            </v-tooltip>

            <v-list-group
                v-else
                :value="item.key"
            >
              <template #activator="{ props }">
                <v-list-item
                    v-bind="props"
                    :prepend-icon="item.icon"
                    :title="$t(item.title)"
                    :active="isInMenuGroup(item)"
                />
              </template>

              <v-list-item
                  v-for="sub in item.sublinks"
                  :key="sub.key"
                  :prepend-icon="sub.icon"
                  :title="$t(sub.title)"
                  :to="sub.to"
                  link
                  @click="closeMobileDrawer"
              />
            </v-list-group>

          </template>
        </v-list>
      </div>

      <div v-if="isMobile" class="drawer-bottom flex-shrink-0">
        <v-divider class="my-2"/>

        <div class="px-4 pb-2 text-caption text-grey">
          Followed Artists
        </div>

        <v-list density="compact" nav max-height="200" style="overflow-y: auto;">
          <v-list-item
              v-for="artist in followedArtists"
              :key="getArtistId(artist)"
              @click="selectArtist(getArtistId(artist))"
          >
            <template #prepend>
              <v-avatar size="28">
                <v-img :src="getArtistImage(artist)" cover/>
              </v-avatar>
            </template>
            <v-list-item-title>{{ getArtistName(artist) }}</v-list-item-title>
          </v-list-item>
        </v-list>

        <v-divider class="my-2"/>

        <div class="px-4 py-3">
          <LangSwitcher/>
        </div>
      </div>

    </div>
  </v-navigation-drawer>
</template>

<style scoped>
.app-drawer :deep(.v-navigation-drawer__content) {
  height: 100% !important;
  display: flex !important;
  flex-direction: column !important;
}

.drawer-content {
  overflow-x: hidden;
  overflow-y: auto;
}

.drawer-bottom {
  background-color: #212121;
  padding-bottom: calc(env(safe-area-inset-bottom) + 16px) !important; /* 防止 iOS 底部白條遮擋 */
}

.drawer-header {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  gap: 8px;
  min-height: 64px;
  padding-inline: 12px;
}

.drawer-header--rail {
  flex-direction: column;
  gap: 2px;
  padding: 8px 0 6px;
}

.drawer-brand {
  display: flex;
  flex: 1;
  align-items: center;
  min-height: 44px;
  min-width: 0;
}

.drawer-header--rail .drawer-brand {
  flex: none;
  justify-content: center;
  width: 44px;
}

.drawer-logo {
  display: block;
  max-width: 100%;
  object-fit: contain;
}
</style>
