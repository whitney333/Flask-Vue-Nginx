<script setup>
import {ref, onMounted, watch, computed} from "vue";
import axios from "@/axios";
import StatusChip from "@/components/StatusChip.vue"
import {loadAdminArtistOptions} from "@/libs/adminArtistOptions.js";
import {getAuth} from "firebase/auth";

// dropdown list options
const typeOptions = ["Drama", "Movie", "Variety Show"]
const countryOptions = ["South Korea", "United States", "Japan", "China", "Other"]
const languageOptions = ["Korean", "English", "Japanese", "Chinese", "Other"]
const genreOptions = ["Action", "Romance", "Comedy", "Thriller", "Horror", "Fantasy", "Historical", "Slice of Life", "Mystery"]
const currentYear = new Date().getFullYear()
const broadcastYears = Array.from({ length: currentYear - 1950 + 1 }, (_, i) => 1950 + i)
const broadcastDays = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
const streamingOptions = ["Netflix", "Amazon Prime", "Hulu", "Disney+", "Apple TV+", "Other"]
const premiereOptions = ["Local", "OTT"]

const statusFilterOptions = [
  { title: "On Air", value: "on_air" },
  { title: "Completed", value: "completed" },
  { title: "Upcoming", value: "upcoming" },
  { title: "Unknown", value: "unknown" },
]
const dramaName = (drama) => drama.name || drama.name_in_korean || "Untitled drama";
const dramaInitial = (drama) => (Array.from(dramaName(drama).trim())[0] || "—").toUpperCase();

const thumbnailFile = ref(null);
const dramas = ref([]);
const loading = ref(true);
const listError = ref(false);
const showDialog = ref(false);
const datePickerMenu = ref(false);
const artistOptions = ref([]);
const artistsLoading = ref(false);

// pagination
const page = ref(1); // current page
const limit = ref(10); // per page limit
const total = ref(0); // total count
const totalPages = computed(() => Math.max(1, Math.ceil(total.value / limit.value)));
const firstResult = computed(() => (page.value - 1) * limit.value + 1);
const lastResult = computed(() => Math.min(page.value * limit.value, total.value));
const paginationOptions = [10, 20, 50];
const changePageSize = (size) => {
  page.value = 1;
  limit.value = size;
};

// edit drama info
const showEditDialog = ref(false);
const selectedDrama = ref({});
const detailLoading = ref(false);
const detailError = ref(false);
const activeSection = ref("basic");
const detailSections = [
  { key: "basic", title: "Basic info" },
  { key: "broadcast", title: "Broadcast" },
  { key: "cast", title: "Production" },
];
const editSection = ref({
  basic: false,
  broadcast: false,
  cast: false
});

// alert message
const snackbar = ref({
  show: false,
  message: "",
  color: "info"
});
const showMessage = (msg, color = "info") => {
  snackbar.value.message = msg;
  snackbar.value.color = color;
  snackbar.value.show = true;
};

// change drama status
const deleteDialog = ref(false);
const selectedDramaId = ref(null);
const selectedDramaName = ref("");

// add new drama
const showAddDialog = ref(false);
const addingDrama = ref(false);
const onAirMenu = ref(false);
const onAirPicker = ref(null);
const onAirText = ref(""); 
const finaleMenu = ref(false);
const finalePicker = ref(null);
const finaleText = ref("");
const broadcastTimeMenu = ref(false);
const newDrama = ref({
  drama_id: "",
  // drama name
  name: "",
  name_in_korean: "",
  genre: [],
  type: "Drama",
  // datetime
  onair_date: "",
  finale: "",
  broadcast_year: currentYear,
  broadcast_day: [],
  broadcast_time: "",
  // series
  episode: "",
  special_episode: "",
  // production
  director: [],
  screenwriter: [],
  production: [],
  // OTT or local
  premiere_channel: [],
  streaming: [],
  country: "",
  language: "",
  thumbnail: "",
  // artists who are in the drama
  starring: [],
});

const setOnAirDate = (value) => {
  if (!value) return

  let formatted = ""
  if (typeof value === "string") {
    formatted = value.substring(0, 10)
  } else if (value instanceof Date) {
    const year = value.getFullYear()
    const month = String(value.getMonth() + 1).padStart(2, "0")
    const day = String(value.getDate()).padStart(2, "0")
    formatted = `${year}-${month}-${day}`
  }
  
  onAirText.value = formatted
  newDrama.value.onair_date = formatted
  onAirMenu.value = false
  // Also update onAirPicker for consistency if it's a Date object
  onAirPicker.value = value instanceof Date ? value : new Date(value)
}

const setFinaleDate = (value) => {
  if (!value) return

  let formatted = ""
  if (typeof value === "string") {
    formatted = value.substring(0, 10)
  } else if (value instanceof Date) {
    const year = value.getFullYear()
    const month = String(value.getMonth() + 1).padStart(2, "0")
    const day = String(value.getDate()).padStart(2, "0")
    formatted = `${year}-${month}-${day}`
  }
  
  finaleText.value = formatted
  newDrama.value.finale = formatted
  finaleMenu.value = false
  // Also update finalePicker for consistency
  finalePicker.value = value instanceof Date ? value : new Date(value)
}

// fetch all dramas
const fetchDramas = async () => {
  loading.value = true;
  listError.value = false;
  try {
    const res = await axios.get(
        `/admin/v1/dramas`, {
          params: {
            page: page.value,
            limit: limit.value,
            name: filters.value.name.trim(),
            type: filters.value.type,
            status: filters.value.status,
            broadcast_year: filters.value.broadcast_year,
            artist_id: filters.value.artist_id
          }
        }
    )
    dramas.value = res.data.data.map(d => ({
      ...d,
      computedStatus: dramaStatus(d.onair_date, d.finale)
    }));
    total.value = res.data.total;
  } catch (err) {
    listError.value = true;
    console.error("Error fetching dramas:", err);
  } finally {
    loading.value = false;
  }
};

// The artist list is large: load it on first use (artist filter, add or detail dialog),
// then reuse it for the rest of the visit.
const fetchArtistOptions = async () => {
  if (artistOptions.value.length) return;
  artistsLoading.value = true;
  try {
    artistOptions.value = await loadAdminArtistOptions();
  } catch (err) {
    console.error("Error fetching artist list:", err)
    showMessage("Failed to load artists. Please try again.", "error");
  } finally {
    artistsLoading.value = false;
  }
};

const getArtistLabel = (artist) => {
  if (!artist || typeof artist !== "object") return "";

  const englishName = artist.artist_en_name || artist.artist_id || "";
  const koreanName = artist.artist_kr_name || "";

  return koreanName ? `${englishName} (${koreanName})` : englishName;
};

const typeClass = (t) => {
  switch (t.toLowerCase()) {
    case "drama":
      return "drama-type-drama"
    case "movie":
      return "drama-type-movie"
    case "variety show":
      return "drama-type-variety"
    default:
      return ""
  }
}

const isDramaCompleted = (premiere, finale) => {
  const now = Date.now();

  const formatCheck = (dateStr) => {
    if (!dateStr) return NaN;
    const normalized = typeof dateStr === 'string' ? dateStr.replace(/-/g, '/') : dateStr;
    const t = new Date(normalized).getTime();
    return Number.isNaN(t) ? NaN : t;
  };

  const premiereTime = formatCheck(premiere);
  const finaleTime = formatCheck(finale);

  // 1. no onair & finale date > Unknown
  if (Number.isNaN(premiereTime) && Number.isNaN(finaleTime)) {
    return { label: "Unknown", color: "grey" };
  }

  // 2. completed
  if (!Number.isNaN(finaleTime) && finaleTime < now) {
    return { label: "Completed", color: "success" };
  }

  // 3. not yet premiere
  if (!Number.isNaN(premiereTime) && now < premiereTime) {
    return { label: "Upcoming", color: "info" };
  }

  // 4.（now >= premiere && now <= finale） > On Air
  // or（now >= premiereTime, but still no finale date）
  return { label: "On Air", color: "warning" };
}

const dramaStatus = (onair_date, finale) => {
  if (!onair_date && !finale) {
    return {
      label: "Unknown",
      color: "grey"
    }
  }

  return isDramaCompleted(onair_date, finale)
}

const addDrama = async () => {
  if (addingDrama.value) return;
  addingDrama.value = true;
  const auth = getAuth()
  const user = auth.currentUser
  if (!user) {
    showMessage("Please login first.", "error")
    addingDrama.value = false
    return
  }
  try {
    const normalizedStarring = Array.isArray(newDrama.value.starring)
      ? newDrama.value.starring.map(v => String(v || "").trim()).filter(Boolean)
      : []

    const normalizeChipField = (val) => {
      if (Array.isArray(val)) {
        return val.map(v => String(v).trim()).filter(Boolean).join(", ")
      }
      return val ? String(val).trim() : ""
    }

    const payload = {
      ...newDrama.value,
      director: normalizeChipField(newDrama.value.director),
      production: normalizeChipField(newDrama.value.production),
      screenwriter: normalizeChipField(newDrama.value.screenwriter),
      starring: normalizedStarring
    }

    await axios.post(
        `/admin/v1/dramas`,
        payload, {
          headers: {
            "Content-Type": "application/json",
          }
        }
    )
    showMessage("Drama added successfully.", "success");
    showAddDialog.value = false;
    onAirText.value = ""
    finaleText.value = ""
    newDrama.value = {
      broadcast_year: currentYear,
      type: "Drama",
      genre: [],
      starring: [],
      broadcast_day: [],
      premiere_channel: [],
      streaming: [],
    }
    fetchDramas();
  } catch (err) {
    if (err.response?.status === 409) {
      showMessage("Drama already exists.", "error")
    } else {
      showMessage("Server error.", "error")
    }
  } finally {
    addingDrama.value = false
  }
}

const openDramaDetail = (id) => {
  activeSection.value = "basic";
  viewDramaDetail(id);
}

const viewDramaDetail = async (id) => {
  showDialog.value = true;
  detailLoading.value = true;
  detailError.value = false;
  selectedDrama.value = {};
  editSection.value = {
    basic: false,
    broadcast: false,
    cast: false
  };

  try {
    const res = await axios.get(
        `/admin/v1/dramas/${id}`,
        {}
    );
    const data = res.data.data || {};
    selectedDrama.value = {
      ...data,
      genre: Array.isArray(data.genre) ? data.genre : [],
      broadcast_day: Array.isArray(data.broadcast_day) ? data.broadcast_day : [],
      premiere_channel: Array.isArray(data.premiere_channel) ? data.premiere_channel : [],
      streaming: Array.isArray(data.streaming) ? data.streaming : [],
      director: Array.isArray(data.director) ? data.director : [],
      production: Array.isArray(data.production) ? data.production : [],
      screenwriter: Array.isArray(data.screenwriter) ? data.screenwriter : [],
      starring: Array.isArray(data.starring) ? data.starring : []
    };

    onAirPicker.value = data.onair_date ? new Date(data.onair_date) : null
    finalePicker.value = data.finale ? new Date(data.finale) : null
  } catch (err) {
    detailError.value = true;
    console.error("Fetch drama details failed:", err);
  } finally {
    detailLoading.value = false;
  }
}

const updateDrama = async (section, dramaId) => {
  try {
    const normalizeChipField = (val) => {
      if (Array.isArray(val)) {
        return val.map(v => String(v).trim()).filter(Boolean).join(", ")
      }
      return val ? String(val).trim() : ""
    }

    const normalizedStarring = Array.isArray(selectedDrama.value.starring)
      ? selectedDrama.value.starring.map(v => String(v || "").trim()).filter(Boolean)
      : []

    let payload = {
      ...selectedDrama.value,
      director: normalizeChipField(selectedDrama.value.director),
      production: normalizeChipField(selectedDrama.value.production),
      screenwriter: normalizeChipField(selectedDrama.value.screenwriter),
      starring: normalizedStarring
    }
    
    const res = await axios.patch(
        `/admin/v1/dramas/${dramaId}`,
        payload, {
          headers: {}
        }
    );
    fetchDramas();
  } catch (err) {
    console.error("Update failed:", err);
  }
}

const startEdit = (section) => {
  editSection.value[section] = true;
};

const saveSection = async (section) => {
  try {
    const dramaId = selectedDrama.value.id;
    await updateDrama(section, dramaId);
    editSection.value[section] = false;
  } catch (err) {
    console.error("Save failed", err);
  }
};

const cancelSection = (section) => {
  editSection.value[section] = false;
  // Reload drama to reset changes
  viewDramaDetail(selectedDrama.value.id);
};

const uploadThumbnail = async () => {
  if (!selectedDrama.value || !selectedDrama.value.drama_id) {
    alert("Please add drama first")
    return
  }
  if (!thumbnailFile.value) {
    alert("Please choose image")
    return
  }

  const formData = new FormData()
  formData.append("file", thumbnailFile.value)
  formData.append("drama_id", selectedDrama.value.drama_id)
  formData.append("name", selectedDrama.value.name)

  try {
    const res = await axios.post(
      "/admin/v1/dramas/upload/thumbnail",
      formData,
      {
        headers: {
          "Content-Type": "multipart/form-data"
        }
      }
    )
    selectedDrama.value.thumbnail = res.data.url
    thumbnailFile.value = null
  } catch (err) {
    console.error(err)
    alert("Upload failed")
  }
}

const confirmChangeStatus = async () => {
  try {
    await axios.patch(`/admin/v1/dramas/${selectedDramaId.value}/status`,
        {}, {})
    deleteDialog.value = false;
    fetchDramas();
  } catch (err) {
    console.error("Status change failed:", err);
  }
}

const formatDate = (date) => {
  if (!date) return "-";
  const d = new Date(date);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};

const formatBirthDate = (date) => {
  if (!date) return "-"
  const d = new Date(date)
  if (Number.isNaN(d.getTime())) return "-"
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`
};

const formattedOnAirDate = computed({
  get() {
    const d = selectedDrama.value.onair_date;
    if (!d) return "";
    const date = new Date(d);
    return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
  },
  set(val) {
    selectedDrama.value.onair_date = val;
  }
});

const filters = ref({
  name: "",
  type: "",
  status: "",
  broadcast_year: "",
  artist_id: ""
});

const showAdvancedFilters = ref(false);
const hasFilters = ref(false); // filters used by the current list
const advancedFilterCount = computed(() =>
  ["type", "status", "broadcast_year", "artist_id"].filter((key) => filters.value[key]).length
);
const canReset = computed(() => hasFilters.value || Object.values(filters.value).some(Boolean));

const onFilterChange = () => {
  page.value = 1;
  hasFilters.value = Object.values(filters.value).some((value) => String(value ?? "").trim());
  fetchDramas()
};

const resetFilters = () => {
  filters.value.name = "";
  filters.value.type = "";
  filters.value.status = "";
  filters.value.broadcast_year = "";
  filters.value.artist_id = "";
  page.value = 1
  hasFilters.value = false
  fetchDramas()
}

onMounted(() => {
  fetchDramas();
});

watch([showAddDialog, showDialog], ([isAddOpen, isDetailOpen]) => {
  if (isAddOpen || isDetailOpen) fetchArtistOptions();
});

watch([page, limit], () => {
  fetchDramas();
});
</script>

<template>
  <section class="drama-page" aria-labelledby="dramas-title">
    <div class="drama-shell">
      <header class="drama-heading">
        <div class="drama-heading-title">
          <div class="drama-heading-icon" aria-hidden="true"><v-icon icon="mdi-television-classic" /></div>
          <div>
            <h1 id="dramas-title">Dramas</h1>
            <p v-if="!loading && !listError">{{ total.toLocaleString() }} {{ hasFilters ? "matching" : "registered" }} {{ total === 1 ? "title" : "titles" }}</p>
          </div>
        </div>
        <v-btn color="indigo-darken-2" variant="flat" prepend-icon="mdi-plus" class="text-none drama-add-button" @click="showAddDialog = true">
          Add drama
        </v-btn>
      </header>

      <div class="drama-directory">
        <!-- Outlines use ring-* because Vuetify's .border utility is !important and overrides Tailwind border colors -->
        <form class="grid gap-4 p-4 shadow-[inset_0_-1px_0_#e5e7eb] lg:p-5" aria-label="Filter dramas" @submit.prevent="onFilterChange">
          <div class="grid grid-cols-1 items-end gap-3 sm:grid-cols-2 lg:grid-cols-[minmax(0,1fr)_auto]">
            <div class="flex min-w-0 flex-col">
              <label for="drama-filter-name" class="mb-1 text-sm font-medium text-gray-700">Drama name</label>
              <div class="relative">
                <span class="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3 text-gray-500" aria-hidden="true">
                  <i class="mdi mdi-magnify text-lg"></i>
                </span>
                <input
                  id="drama-filter-name"
                  v-model="filters.name"
                  type="text"
                  placeholder="Search drama..."
                  class="h-11 w-full rounded-lg pl-10 pr-10 text-sm text-gray-700 ring-1 ring-inset ring-gray-300 transition placeholder:text-gray-500 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                />
                <button
                  v-if="filters.name"
                  type="button"
                  aria-label="Clear drama name"
                  class="absolute inset-y-0 right-2 px-1 text-gray-500 hover:text-gray-700"
                  @click="filters.name = ''"
                >
                  <i class="mdi mdi-close-circle" aria-hidden="true"></i>
                </button>
              </div>
            </div>
            <div class="flex flex-wrap items-center gap-2">
              <button
                type="button"
                class="inline-flex h-11 flex-auto items-center justify-center gap-2 rounded-lg px-4 text-sm font-medium text-gray-700 ring-1 ring-inset ring-gray-300 transition hover:bg-gray-50 focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 sm:flex-none"
                :aria-expanded="showAdvancedFilters"
                aria-controls="drama-advanced-filters"
                @click="showAdvancedFilters = !showAdvancedFilters"
              >
                <i class="mdi mdi-tune-variant text-lg" aria-hidden="true"></i>
                Filters{{ advancedFilterCount ? ` (${advancedFilterCount})` : "" }}
              </button>
              <button
                type="submit"
                class="h-11 flex-auto rounded-lg bg-indigo-600 px-4 text-sm font-medium text-white transition hover:bg-indigo-700 focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 focus-visible:ring-offset-2 sm:flex-none"
              >
                Apply
              </button>
              <button
                v-if="canReset"
                type="button"
                class="h-11 flex-auto rounded-lg px-4 text-sm font-medium text-gray-600 transition hover:bg-gray-100 focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 sm:flex-none"
                @click="resetFilters"
              >
                Reset
              </button>
            </div>
          </div>
          <div
            v-show="showAdvancedFilters"
            id="drama-advanced-filters"
            class="grid grid-cols-1 items-end gap-3 sm:grid-cols-2 lg:grid-cols-[repeat(3,minmax(0,1fr))_minmax(0,1.6fr)]"
          >
            <div class="flex min-w-0 flex-col">
              <label for="drama-filter-type" class="mb-1 text-sm font-medium text-gray-700">Type</label>
              <div class="relative">
                <select
                  id="drama-filter-type"
                  v-model="filters.type"
                  class="h-11 w-full appearance-none rounded-lg pl-3 pr-9 text-sm ring-1 ring-inset ring-gray-300 transition focus:outline-none focus:ring-2 focus:ring-indigo-500"
                  :class="filters.type ? 'text-gray-700' : 'text-gray-500'"
                >
                  <option value="">All types</option>
                  <option v-for="opt in typeOptions" :key="opt" :value="opt" class="text-gray-700">{{ opt }}</option>
                </select>
                <span class="pointer-events-none absolute inset-y-0 right-3 flex items-center text-gray-500" aria-hidden="true">
                  <i class="mdi mdi-menu-down text-xl"></i>
                </span>
              </div>
            </div>
            <div class="flex min-w-0 flex-col">
              <label for="drama-filter-status" class="mb-1 text-sm font-medium text-gray-700">Status</label>
              <div class="relative">
                <select
                  id="drama-filter-status"
                  v-model="filters.status"
                  class="h-11 w-full appearance-none rounded-lg pl-3 pr-9 text-sm ring-1 ring-inset ring-gray-300 transition focus:outline-none focus:ring-2 focus:ring-indigo-500"
                  :class="filters.status ? 'text-gray-700' : 'text-gray-500'"
                >
                  <option value="">All statuses</option>
                  <option v-for="opt in statusFilterOptions" :key="opt.value" :value="opt.value" class="text-gray-700">{{ opt.title }}</option>
                </select>
                <span class="pointer-events-none absolute inset-y-0 right-3 flex items-center text-gray-500" aria-hidden="true">
                  <i class="mdi mdi-menu-down text-xl"></i>
                </span>
              </div>
            </div>
            <div class="flex min-w-0 flex-col">
              <label for="drama-filter-year" class="mb-1 text-sm font-medium text-gray-700">Year</label>
              <div class="relative">
                <select
                  id="drama-filter-year"
                  v-model="filters.broadcast_year"
                  class="h-11 w-full appearance-none rounded-lg pl-3 pr-9 text-sm ring-1 ring-inset ring-gray-300 transition focus:outline-none focus:ring-2 focus:ring-indigo-500"
                  :class="filters.broadcast_year ? 'text-gray-700' : 'text-gray-500'"
                >
                  <option value="">All years</option>
                  <option v-for="year in broadcastYears" :key="year" :value="year" class="text-gray-700">{{ year }}</option>
                </select>
                <span class="pointer-events-none absolute inset-y-0 right-3 flex items-center text-gray-500" aria-hidden="true">
                  <i class="mdi mdi-menu-down text-xl"></i>
                </span>
              </div>
            </div>
            <!-- The artist list is large, so it keeps Vuetify's virtualized autocomplete -->
            <div class="flex min-w-0 flex-col">
              <label for="drama-filter-artist" class="mb-1 text-sm font-medium text-gray-700">Artist</label>
              <v-autocomplete
                  id="drama-filter-artist"
                  v-model="filters.artist_id"
                  :items="artistOptions"
                  :loading="artistsLoading"
                  @update:focused="(isFocused) => isFocused && fetchArtistOptions()"
                  :item-title="getArtistLabel"
                  item-value="id"
                  density="compact"
                  variant="outlined"
                  rounded="lg"
                  class="drama-artist-filter"
                  :menu-props="{ maxWidth: 360, contentClass: 'artist-filter-menu' }"
                  hide-details
                  clearable
                  placeholder="All artists"
              >
                <template #item="{ props, item }">
                  <v-list-item v-bind="props" :title="undefined" :subtitle="undefined">
                    <template #prepend>
                      <v-avatar size="32">
                        <v-img :src="item.raw.image" alt="" />
                      </v-avatar>
                    </template>
                    <v-list-item-title class="artist-filter-menu__title">{{ getArtistLabel(item.raw) }}</v-list-item-title>
                    <v-list-item-subtitle>Birth: {{ formatBirthDate(item.raw.birth) }}</v-list-item-subtitle>
                  </v-list-item>
                </template>
                <template #selection="{ item }">
                  <span class="block truncate text-sm">
                    {{ getArtistLabel(item.raw) }}
                  </span>
                </template>
              </v-autocomplete>
            </div>
          </div>
        </form>

        <div v-if="loading" class="drama-list-state" role="status" aria-label="Loading dramas">
          <v-skeleton-loader type="list-item-avatar-two-line@4" aria-hidden="true" />
        </div>
        <div v-else-if="listError" class="drama-list-state">
          <v-alert type="error" variant="tonal">Could not load the drama list.</v-alert>
          <v-btn color="indigo-darken-2" variant="tonal" class="text-none" @click="fetchDramas">Retry</v-btn>
        </div>
        <div v-else-if="!dramas.length" class="drama-list-state drama-empty-state" role="status">
          <v-icon icon="mdi-movie-search-outline" size="28" aria-hidden="true" />
          <p>{{ hasFilters ? "No dramas match these filters." : "No dramas yet." }}</p>
          <v-btn v-if="hasFilters" color="indigo-darken-2" variant="tonal" class="text-none" @click="resetFilters">Clear filters</v-btn>
          <v-btn v-else color="indigo-darken-2" variant="tonal" class="text-none" @click="showAddDialog = true">Add drama</v-btn>
        </div>
        <table v-else class="drama-table" role="table" aria-label="Drama list">
          <thead role="rowgroup">
            <tr role="row">
              <th scope="col" role="columnheader">Drama</th>
              <th scope="col" role="columnheader">Type</th>
              <th scope="col" role="columnheader">Year</th>
              <th scope="col" role="columnheader">Status</th>
              <th scope="col" role="columnheader" class="drama-actions-heading">Actions</th>
            </tr>
          </thead>
          <tbody role="rowgroup">
            <tr v-for="d in dramas" :key="d.id ?? d.drama_id" role="row">
              <th scope="row" role="rowheader" class="drama-identity-cell">
                <div class="drama-identity">
                  <div class="drama-poster">
                    <v-img v-if="d.thumbnail" :src="d.thumbnail" alt="" cover>
                      <template #error>{{ dramaInitial(d) }}</template>
                    </v-img>
                    <span v-else>{{ dramaInitial(d) }}</span>
                  </div>
                  <div class="drama-name">
                    <strong>{{ dramaName(d) }}</strong>
                    <small v-if="d.name && d.name_in_korean" lang="ko" class="drama-korean-name">{{ d.name_in_korean }}</small>
                    <small v-if="d.drama_id" class="drama-number">#{{ d.drama_id }}</small>
                  </div>
                </div>
              </th>
              <td role="cell">
                <span class="drama-mobile-label" aria-hidden="true">Type</span>
                <span v-if="d.type" class="drama-type-chip" :class="typeClass(d.type)">{{ d.type }}</span>
                <span v-else>—</span>
              </td>
              <td role="cell">
                <span class="drama-mobile-label" aria-hidden="true">Year</span>
                <span class="drama-number">{{ d.broadcast_year || "—" }}</span>
              </td>
              <td role="cell">
                <span class="drama-mobile-label" aria-hidden="true">Status</span>
                <v-chip size="small" variant="tonal" :color="d.computedStatus.color">
                  {{ d.computedStatus.label }}
                </v-chip>
              </td>
              <td role="cell" class="drama-actions-cell">
                <div class="drama-row-actions">
                  <v-btn size="small" color="indigo-darken-2" variant="text" class="text-none" :aria-label="`View ${dramaName(d)}`" @click="openDramaDetail(d.id)">View details</v-btn>
                </div>
              </td>
            </tr>
          </tbody>
        </table>

        <footer v-if="!loading && !listError && (dramas.length || page > 1)" class="drama-pagination">
          <label class="drama-page-size">
            <span>Rows per page</span>
            <select :value="limit" @change="changePageSize(Number($event.target.value))">
              <option v-for="size in paginationOptions" :key="size" :value="size">{{ size }}</option>
            </select>
          </label>
          <span v-if="dramas.length" class="drama-page-range">{{ firstResult }}–{{ lastResult }} of {{ total }}</span>
          <nav class="drama-pager" aria-label="Drama pages">
            <v-btn icon="mdi-page-first" variant="text" size="small" aria-label="First page" :disabled="page <= 1" @click="page = 1" />
            <v-btn icon="mdi-chevron-left" variant="text" size="small" aria-label="Previous page" :disabled="page <= 1" @click="page--" />
            <span class="drama-page-number" :aria-label="`Page ${page} of ${totalPages}`">{{ page }} / {{ totalPages }}</span>
            <v-btn icon="mdi-chevron-right" variant="text" size="small" aria-label="Next page" :disabled="page >= totalPages" @click="page++" />
            <v-btn icon="mdi-page-last" variant="text" size="small" aria-label="Last page" :disabled="page >= totalPages" @click="page = totalPages" />
          </nav>
        </footer>
      </div>
    </div>

    <!-- Add New Drama Dialog -->
    <v-dialog v-model="showAddDialog" max-width="800" scrollable :persistent="addingDrama" aria-labelledby="add-drama-title">
      <v-card class="drama-dialog">
        <header class="drama-dialog-header">
          <h2 id="add-drama-title">Add drama</h2>
          <v-btn icon="mdi-close" variant="text" aria-label="Close add drama dialog" :disabled="addingDrama" @click="showAddDialog = false" />
        </header>

        <v-card-text class="drama-dialog-body">
          <!-- drama basic info  -->
          <div class="drama-form-heading">
            <h3>Basic Info</h3>
          </div>
          <v-row dense>
            <v-col cols="12" md="6">
              <v-text-field
                  label="Drama ID (Auto-generated)"
                  v-model="newDrama.drama_id"
                  variant="underlined"
                  readonly
                  hint="Will be generated on save"
                  persistent-hint/>
            </v-col>
            <v-col cols="12" md="6">
              <v-text-field
                  label="Drama Seq (Auto-generated)"
                  v-model="newDrama.drama_seq"
                  variant="underlined"
                  readonly
              />
            </v-col>
            <v-col cols="12" md="6">
              <v-text-field
                  label="Name (EN)"
                  v-model="newDrama.name"
                  variant="underlined"/>
            </v-col>
            <v-col cols="12" md="6">
              <v-text-field
                  label="Name (KR)"
                  v-model="newDrama.name_in_korean"
                  variant="underlined"/>
            </v-col>
            <v-col cols="12" md="6">
              <v-select
                  label="Type"
                  v-model="newDrama.type"
                  :items="typeOptions"
                  variant="underlined"/>
            </v-col>
            <v-col cols="12" md="6">
              <v-select
                  label="Genre"
                  v-model="newDrama.genre"
                  :items="genreOptions"
                  multiple
                  variant="underlined"/>
            </v-col>
            <v-col cols="12" md="6">
              <v-text-field
                  label="Episodes"
                  v-model="newDrama.episode"
                  variant="underlined"/>
            </v-col>
            <v-col cols="12" md="6">
              <v-text-field
                  label="Special Episodes"
                  v-model="newDrama.special_episode"
                  variant="underlined"/>
            </v-col>
            <v-col cols="12" md="6">
              <v-select
                  label="Country"
                  v-model="newDrama.country"
                  :items="countryOptions"
                  variant="underlined"/>
            </v-col>
            <v-col cols="12" md="6">
              <v-select
                  label="Language"
                  v-model="newDrama.language"
                  :items="languageOptions"
                  variant="underlined"/>
            </v-col>
            <v-col cols="12">
              <v-autocomplete
                  label="Starring"
                  v-model="newDrama.starring"
                  :items="artistOptions"
                  :loading="artistsLoading"
                  :item-title="getArtistLabel"
                  item-value="id"
                  multiple
                  chips
                  clearable
                  variant="underlined"
                  hint="Select artists"
                  persistent-hint>
                <template #item="{ props, item }">
                  <v-list-item v-bind="props" :title="undefined" :subtitle="undefined">
                    <template #prepend>
                      <v-avatar size="32">
                        <v-img :src="item.raw.image" alt="" />
                      </v-avatar>
                    </template>
                    <v-list-item-title>{{ getArtistLabel(item.raw) }}</v-list-item-title>
                    <v-list-item-subtitle>Birth: {{ formatBirthDate(item.raw.birth) }}</v-list-item-subtitle>
                  </v-list-item>
                </template>
                <template #selection="{ item }">
                  <v-chip size="small" class="ma-1" label>
                    {{ getArtistLabel(item.raw) }}
                  </v-chip>
                </template>
              </v-autocomplete>
            </v-col>
          </v-row>

          <v-divider class="drama-form-divider" />

          <!-- broadcast info -->
          <div class="drama-form-heading">
            <h3>Broadcast Info</h3>
          </div>

          <v-row dense>
            <v-col cols="12" md="4">
              <v-select
                  label="Broadcast Year"
                  v-model="newDrama.broadcast_year"
                  :items="broadcastYears"
                  variant="underlined"/>
            </v-col>
            <v-col cols="12" md="4">
              <v-select
                  label="Broadcast Day"
                  v-model="newDrama.broadcast_day"
                  :items="broadcastDays"
                  multiple
                  variant="underlined"/>
            </v-col>
            <v-col cols="12" md="4">
              <v-menu
                  v-model="broadcastTimeMenu"
                  :close-on-content-click="false"
                  transition="scale-transition"
                  offset-y>
                <template #activator="{ props }">
                  <v-text-field
                      v-model="newDrama.broadcast_time"
                      label="Broadcast Time"
                      variant="underlined"
                      readonly
                      v-bind="props"
                      hint="e.g. 21:00"
                      persistent-hint/>
                </template>
                <v-list>
                  <v-list-item>
                    <input
                        type="time"
                        v-model="newDrama.broadcast_time"
                        class="drama-time-input"
                        @change="broadcastTimeMenu = false"
                    />
                  </v-list-item>
                </v-list>
              </v-menu>
            </v-col>
            <v-col cols="12" md="6">
              <v-menu v-model="onAirMenu"
                      :close-on-content-click="false"
                      transition="scale-transition"
                      offset-y>
                <template #activator="{ props }">
                  <v-text-field
                      v-model="onAirText"
                      label="On-Air Date"
                      variant="underlined"
                      readonly
                      v-bind="props"/>
                </template>
                <v-date-picker
                    v-model="onAirPicker"
                    @update:model-value="setOnAirDate"
                    no-title color="primary"/>
              </v-menu>
            </v-col>
            <v-col cols="12" md="6">
              <v-menu
                  v-model="finaleMenu"
                  :close-on-content-click="false"
                  transition="scale-transition"
                  offset-y>
                <template #activator="{ props }">
                  <v-text-field
                      v-model="finaleText"
                      label="Finale Date"
                      variant="underlined"
                      readonly
                      v-bind="props"/>
                </template>
                <v-date-picker
                    v-model="finalePicker"
                    @update:model-value="setFinaleDate"
                    no-title
                    color="primary"/>
              </v-menu>
            </v-col>
            <v-col cols="12" md="6">
              <v-select
                  label="Premiere Channel"
                  v-model="newDrama.premiere_channel"
                  :items="premiereOptions"
                  multiple
                  variant="underlined"/>
            </v-col>
            <v-col cols="12" md="6">
              <v-select
                  label="Streaming"
                  v-model="newDrama.streaming"
                  :items="streamingOptions"
                  multiple
                  variant="underlined"/>
            </v-col>
          </v-row>

          <v-divider class="drama-form-divider" />

          <!-- production info -->
          <div class="drama-form-heading">
            <h3>Production Info</h3>
          </div>

          <v-row dense>
            <v-col cols="12">
              <v-combobox
                  label="Director"
                  v-model="newDrama.director"
                  multiple
                  chips
                  clearable
                  variant="underlined"
                  hint="Press Enter to add"
                  persistent-hint/>
            </v-col>
            <v-col cols="12">
              <v-combobox
                  label="Production"
                  v-model="newDrama.production"
                  multiple
                  chips
                  clearable
                  variant="underlined"
                  hint="Press Enter to add"
                  persistent-hint/>
            </v-col>
            <v-col cols="12">
              <v-combobox
                  label="Screenwriter"
                  v-model="newDrama.screenwriter"
                  multiple
                  chips
                  clearable
                  variant="underlined"
                  hint="Press Enter to add"
                  persistent-hint/>
            </v-col>
          </v-row>
        </v-card-text>

        <v-card-actions class="drama-dialog-actions">
          <v-btn variant="text" class="text-none" :disabled="addingDrama" @click="showAddDialog = false">Cancel</v-btn>
          <v-btn color="indigo-darken-2" variant="flat" class="text-none" :loading="addingDrama" :disabled="addingDrama" @click="addDrama">Add drama</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <!-- Snackbar -->
    <v-snackbar v-model="snackbar.show" :color="snackbar.color" timeout="1500" location="top">
      {{ snackbar.message }}
    </v-snackbar>

    <!-- Drama Details Dialog -->
    <v-dialog v-model="showDialog" max-width="840" scrollable aria-labelledby="drama-detail-title">
      <v-card class="drama-dialog">
        <header class="drama-dialog-header">
          <div class="drama-detail-title">
            <div v-if="selectedDrama.id" class="drama-poster drama-poster-lg">
              <v-img v-if="selectedDrama.thumbnail" :src="selectedDrama.thumbnail" alt="" cover>
                <template #error>{{ dramaInitial(selectedDrama) }}</template>
              </v-img>
              <span v-else>{{ dramaInitial(selectedDrama) }}</span>
            </div>
            <div>
              <h2 id="drama-detail-title">{{ selectedDrama.id ? dramaName(selectedDrama) : "Drama details" }}</h2>
              <p v-if="selectedDrama.id">{{ [selectedDrama.name && selectedDrama.name_in_korean !== selectedDrama.name ? selectedDrama.name_in_korean : null, selectedDrama.drama_id ? `#${selectedDrama.drama_id}` : null].filter(Boolean).join(" · ") }}</p>
            </div>
          </div>
          <v-btn icon="mdi-close" variant="text" aria-label="Close drama details" @click="showDialog = false" />
        </header>

        <v-tabs v-if="!detailLoading && !detailError" v-model="activeSection" color="indigo-darken-2" class="drama-detail-tabs" show-arrows>
          <v-tab v-for="section in detailSections" :id="`drama-tab-${section.key}`" :key="section.key" :value="section.key" :aria-controls="`drama-panel-${section.key}`" class="text-none">
            {{ section.title }}
            <span v-if="editSection[section.key]" class="edit-dot" aria-label="Editing" />
          </v-tab>
        </v-tabs>

        <v-card-text class="drama-dialog-body">
          <v-skeleton-loader v-if="detailLoading" type="heading, paragraph, paragraph" role="status" aria-label="Loading drama details" />
          <v-alert v-else-if="detailError" type="error" variant="tonal">Could not load the drama details.</v-alert>

          <div v-else>
            <!-- Part 1: Basic Info -->
            <section v-show="activeSection === 'basic'" id="drama-panel-basic" role="tabpanel" aria-labelledby="drama-tab-basic">
              <div class="drama-section-heading">
                <div class="drama-section-title">
                  <h3>Basic info</h3>
                  <StatusChip :edit="editSection.basic"/>
                </div>
                <div class="flex gap-2">
                  <v-btn v-if="!editSection.basic" prepend-icon="mdi-pencil-outline" variant="tonal" color="indigo-darken-2" class="text-none" @click="startEdit('basic')">Edit</v-btn>
                  <div v-else class="flex gap-2">
                    <v-btn variant="text" class="text-none" @click="cancelSection('basic')">Cancel</v-btn>
                    <v-btn color="indigo-darken-2" variant="flat" class="text-none" @click="saveSection('basic')">Save</v-btn>
                  </div>
                </div>
              </div>
              <v-row dense>
                <v-col cols="12" md="6">
                  <v-text-field v-model="selectedDrama.drama_id" label="Drama ID" variant="underlined" readonly />
                </v-col>
                <v-col cols="12" md="6">
                  <v-text-field v-model="selectedDrama.drama_sequence" label="Drama Seq" variant="underlined" :readonly="!editSection.basic" />
                </v-col>
                <v-col cols="12" md="6">
                  <v-text-field v-model="selectedDrama.name" label="Name (EN)" variant="underlined" :readonly="!editSection.basic" />
                </v-col>
                <v-col cols="12" md="6">
                  <v-text-field v-model="selectedDrama.name_in_korean" label="Name (KR)" variant="underlined" :readonly="!editSection.basic" />
                </v-col>
                <v-col cols="12" md="6">
                  <v-select v-model="selectedDrama.type" :items="typeOptions" label="Type" variant="underlined" :readonly="!editSection.basic" />
                </v-col>
                <v-col cols="12" md="6">
                  <v-select v-model="selectedDrama.genre" :items="genreOptions" multiple label="Genre" variant="underlined" :readonly="!editSection.basic" />
                </v-col>
                <v-col cols="12" md="6">
                  <v-text-field v-model="selectedDrama.episode" label="Episodes" variant="underlined" :readonly="!editSection.basic" />
                </v-col>
                <v-col cols="12" md="6">
                  <v-text-field v-model="selectedDrama.special_episode" label="Special Episodes" variant="underlined" :readonly="!editSection.basic" />
                </v-col>
                <v-col cols="12" md="6">
                  <v-select v-model="selectedDrama.country" :items="countryOptions" label="Country" variant="underlined" :readonly="!editSection.basic" />
                </v-col>
                <v-col cols="12" md="6">
                  <v-select v-model="selectedDrama.language" :items="languageOptions" label="Language" variant="underlined" :readonly="!editSection.basic" />
                </v-col>
                <v-col cols="12">
                  <v-autocomplete
                      label="Starring"
                      v-model="selectedDrama.starring"
                      :items="artistOptions"
                      :loading="artistsLoading"
                      :item-title="getArtistLabel"
                      item-value="id"
                      multiple
                      chips
                      :clearable="editSection.basic"
                      variant="underlined"
                      :readonly="!editSection.basic"
                      :hint="editSection.basic ? 'Select artists' : undefined"
                      :persistent-hint="editSection.basic">
                    <template #item="{ props, item }">
                      <v-list-item v-bind="props" :title="undefined" :subtitle="undefined">
                        <template #prepend>
                          <v-avatar size="32">
                            <v-img :src="item.raw.image" alt="" />
                          </v-avatar>
                        </template>
                        <v-list-item-title>{{ getArtistLabel(item.raw) }}</v-list-item-title>
                        <v-list-item-subtitle>Birth: {{ formatBirthDate(item.raw.birth) }}</v-list-item-subtitle>
                      </v-list-item>
                    </template>
                    <template #selection="{ item }">
                      <v-chip size="small" class="ma-1" label>
                        {{ getArtistLabel(item.raw) }}
                      </v-chip>
                    </template>
                  </v-autocomplete>
                </v-col>
                <v-col cols="12">
                  <v-text-field
                      v-if="!editSection.basic"
                      v-model="selectedDrama.thumbnail"
                      label="Thumbnail"
                      variant="underlined"
                      readonly />
                  <div v-else class="drama-image-fields">
                    <v-text-field
                        v-model="selectedDrama.thumbnail"
                        label="Thumbnail URL"
                        variant="underlined" />
                    <v-file-input
                        v-model="thumbnailFile"
                        accept="image/*"
                        label="Choose Image"
                        prepend-icon="mdi-image"
                        density="comfortable"
                        :multiple="false"
                        show-size />
                    <v-btn
                        color="indigo"
                        class="text-none"
                        @click="uploadThumbnail"
                        :disabled="!thumbnailFile">
                      Upload
                    </v-btn>
                  </div>
                </v-col>
              </v-row>
            </section>

            <!-- Part 2: Broadcast Info -->
            <section v-show="activeSection === 'broadcast'" id="drama-panel-broadcast" role="tabpanel" aria-labelledby="drama-tab-broadcast">
              <div class="drama-section-heading">
                <div class="drama-section-title">
                  <h3>Broadcast info</h3>
                  <StatusChip :edit="editSection.broadcast"/>
                </div>
                <div class="flex gap-2">
                  <v-btn v-if="!editSection.broadcast" prepend-icon="mdi-pencil-outline" variant="tonal" color="indigo-darken-2" class="text-none" @click="startEdit('broadcast')">Edit</v-btn>
                  <div v-else class="flex gap-2">
                    <v-btn variant="text" class="text-none" @click="cancelSection('broadcast')">Cancel</v-btn>
                    <v-btn color="indigo-darken-2" variant="flat" class="text-none" @click="saveSection('broadcast')">Save</v-btn>
                  </div>
                </div>
              </div>
              <v-row dense>
                <v-col cols="12" md="4">
                  <v-select v-model="selectedDrama.broadcast_year" :items="broadcastYears" label="Year" variant="underlined" :readonly="!editSection.broadcast" />
                </v-col>
                <v-col cols="12" md="4">
                  <v-select v-model="selectedDrama.broadcast_day" :items="broadcastDays" multiple label="Day" variant="underlined" :readonly="!editSection.broadcast" />
                </v-col>
                <v-col cols="12" md="4">
                  <v-menu
                      v-model="broadcastTimeMenu"
                      :close-on-content-click="false"
                      :disabled="!editSection.broadcast"
                      transition="scale-transition"
                      offset-y>
                    <template #activator="{ props }">
                      <v-text-field
                          v-model="selectedDrama.broadcast_time"
                          label="Time"
                          variant="underlined"
                          readonly
                          v-bind="editSection.broadcast ? props : {}" />
                    </template>
                    <v-list>
                      <v-list-item>
                        <input
                            type="time"
                            v-model="selectedDrama.broadcast_time"
                            class="drama-time-input"
                            :disabled="!editSection.broadcast"
                            @change="broadcastTimeMenu = false"
                        />
                      </v-list-item>
                    </v-list>
                  </v-menu>
                </v-col>
                <v-col cols="12" md="6">
                  <v-menu v-model="onAirMenu" :close-on-content-click="false" :disabled="!editSection.broadcast" transition="scale-transition" offset-y>
                    <template #activator="{ props }">
                      <v-text-field
                          :model-value="formatDate(selectedDrama.onair_date)"
                          label="On-Air Date"
                          variant="underlined"
                          readonly
                          v-bind="editSection.broadcast ? props : {}" />
                    </template>
                    <v-date-picker
                        v-model="onAirPicker"
                        @update:model-value="val => { selectedDrama.onair_date = val; onAirMenu = false; }"
                        no-title color="primary" />
                  </v-menu>
                </v-col>
                <v-col cols="12" md="6">
                  <v-menu v-model="finaleMenu" :close-on-content-click="false" :disabled="!editSection.broadcast" transition="scale-transition" offset-y>
                    <template #activator="{ props }">
                      <v-text-field
                          :model-value="formatDate(selectedDrama.finale)"
                          label="Finale Date"
                          variant="underlined"
                          readonly
                          v-bind="editSection.broadcast ? props : {}" />
                    </template>
                    <v-date-picker
                        v-model="finalePicker"
                        @update:model-value="val => { selectedDrama.finale = val; finaleMenu = false; }"
                        no-title color="primary" />
                  </v-menu>
                </v-col>
                <v-col cols="12" md="6">
                  <v-select v-model="selectedDrama.premiere_channel" :items="premiereOptions" multiple label="Premiere Channel" variant="underlined" :readonly="!editSection.broadcast" />
                </v-col>
                <v-col cols="12" md="6">
                  <v-select v-model="selectedDrama.streaming" :items="streamingOptions" multiple label="Streaming" variant="underlined" :readonly="!editSection.broadcast" />
                </v-col>
              </v-row>
            </section>

            <!-- Part 3: Production Info -->
            <section v-show="activeSection === 'cast'" id="drama-panel-cast" role="tabpanel" aria-labelledby="drama-tab-cast">
              <div class="drama-section-heading">
                <div class="drama-section-title">
                  <h3>Production info</h3>
                  <StatusChip :edit="editSection.cast"/>
                </div>
                <div class="flex gap-2">
                  <v-btn v-if="!editSection.cast" prepend-icon="mdi-pencil-outline" variant="tonal" color="indigo-darken-2" class="text-none" @click="startEdit('cast')">Edit</v-btn>
                  <div v-else class="flex gap-2">
                    <v-btn variant="text" class="text-none" @click="cancelSection('cast')">Cancel</v-btn>
                    <v-btn color="indigo-darken-2" variant="flat" class="text-none" @click="saveSection('cast')">Save</v-btn>
                  </div>
                </div>
              </div>
              <v-row dense>
                <v-col cols="12">
                  <v-combobox
                      label="Director"
                      v-model="selectedDrama.director"
                      multiple
                      chips
                      :clearable="editSection.cast"
                      variant="underlined"
                      :readonly="!editSection.cast"
                      :hint="editSection.cast ? 'Press Enter to add' : undefined"
                      :persistent-hint="editSection.cast"/>
                </v-col>
                <v-col cols="12">
                  <v-combobox
                      label="Production"
                      v-model="selectedDrama.production"
                      multiple
                      chips
                      :clearable="editSection.cast"
                      variant="underlined"
                      :readonly="!editSection.cast"
                      :hint="editSection.cast ? 'Press Enter to add' : undefined"
                      :persistent-hint="editSection.cast"/>
                </v-col>
                <v-col cols="12">
                  <v-combobox
                      label="Screenwriter"
                      v-model="selectedDrama.screenwriter"
                      multiple
                      chips
                      :clearable="editSection.cast"
                      variant="underlined"
                      :readonly="!editSection.cast"
                      :hint="editSection.cast ? 'Press Enter to add' : undefined"
                      :persistent-hint="editSection.cast"/>
                </v-col>
              </v-row>
            </section>
          </div>
        </v-card-text>
      </v-card>
    </v-dialog>
  </section>
</template>

<style scoped>
.drama-page,
.drama-dialog {
  --drama-divider: rgba(var(--v-theme-on-surface), 0.12);
  --drama-muted: rgba(var(--v-theme-on-surface), 0.7);
  --drama-tint: rgba(99, 102, 241, 0.12);
}

.drama-page {
  min-height: 100%;
  padding: clamp(1rem, 3vw, 2.5rem);
  background: color-mix(in srgb, rgb(var(--v-theme-background)), #6276a0 5%);
  color: rgb(var(--v-theme-on-background));
}

.drama-shell {
  max-width: 90rem;
  margin-inline: auto;
  container-type: inline-size;
}

.drama-heading,
.drama-pagination,
.drama-dialog-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
}

.drama-heading {
  flex-wrap: wrap;
  margin-block-end: 1.4rem;
}

.drama-heading h1,
.drama-dialog-header h2 {
  margin: 0;
  font-weight: 750;
  letter-spacing: -0.03em;
  overflow-wrap: anywhere;
}

.drama-heading h1 {
  font-size: clamp(1.75rem, 4vw, 2.5rem);
  line-height: 1.15;
}

.drama-heading-title {
  display: flex;
  align-items: center;
  gap: 0.85rem;
}

.drama-heading-title p {
  margin-block: 0.25rem 0;
  color: var(--drama-muted);
  font-size: 0.875rem;
}

.drama-heading-icon {
  display: grid;
  place-items: center;
  width: 3rem;
  height: 3rem;
  border: 1px solid var(--drama-divider);
  border-radius: 0.85rem;
  background: var(--drama-tint);
}

.drama-add-button {
  border-radius: 0.65rem;
}

.drama-directory {
  border: 1px solid var(--drama-divider);
  border-radius: 1.15rem;
  border-top: 3px solid #5252bd;
  background: rgb(var(--v-theme-surface));
  color: rgb(var(--v-theme-on-surface));
  box-shadow: 0 2px 10px rgba(15, 23, 42, 0.06);
}

/* Match the Tailwind filter inputs: 44px tall, gray-300 outline, indigo focus */
.drama-artist-filter :deep(.v-field) {
  --v-field-input-min-height: 44px;
  min-height: 44px;
  font-size: 0.875rem;
}

.drama-artist-filter :deep(.v-field__outline) {
  color: #d1d5db;
  --v-field-border-opacity: 1;
}

.drama-artist-filter :deep(.v-field--focused .v-field__outline) {
  color: #6366f1;
}

.drama-row-actions,
.drama-pager,
.drama-page-size,
.drama-identity,
.drama-detail-title {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.drama-heading .v-btn,
.drama-row-actions .v-btn,
.drama-pager .v-btn,
.drama-dialog-actions .v-btn {
  min-height: 44px;
}

.drama-list-state {
  display: grid;
  justify-items: start;
  gap: 0.75rem;
  padding: 1.25rem;
}

.drama-list-state .v-skeleton-loader {
  width: 100%;
}

.drama-empty-state {
  min-height: 13rem;
  align-content: center;
  justify-items: center;
  color: var(--drama-muted);
  text-align: center;
}

.drama-table {
  width: 100%;
  border-collapse: collapse;
  text-align: start;
  font-size: 0.875rem;
}

.drama-table th,
.drama-table td {
  padding: 0.8rem clamp(0.45rem, 1.25cqw, 1rem);
  text-align: start;
  overflow-wrap: anywhere;
}

.drama-table thead {
  background: rgba(var(--v-theme-on-surface), 0.035);
}

.drama-table thead th,
.drama-mobile-label {
  color: var(--drama-muted);
  font-size: 0.77rem;
  font-weight: 650;
}

.drama-table tbody tr {
  transition: background-color 140ms ease;
}

.drama-table tbody tr + tr {
  border-top: 1px solid var(--drama-divider);
}

.drama-table tbody tr:hover,
.drama-table tbody tr:focus-within {
  background: rgba(var(--v-theme-on-surface), 0.026);
}

.drama-identity,
.drama-detail-title {
  gap: 0.7rem;
  min-width: 0;
}

/* 2:3 poster thumbnail */
.drama-poster {
  display: grid;
  place-items: center;
  flex: none;
  width: 2.5rem;
  aspect-ratio: 2 / 3;
  overflow: hidden;
  border-radius: 0.5rem;
  background: var(--drama-tint);
  color: rgb(var(--v-theme-on-surface));
  font-weight: 700;
}

.drama-poster .v-img {
  width: 100%;
  height: 100%;
}

.drama-poster-lg {
  width: 2.75rem;
}

.drama-name {
  display: grid;
  gap: 0.12rem;
  min-width: 0;
}

.drama-name strong {
  font-size: 0.95rem;
  line-height: 1.25;
}

.drama-name small,
.drama-page-range,
.drama-page-size,
.drama-dialog-header p {
  color: var(--drama-muted);
  font-weight: 400;
}

.drama-name .drama-korean-name {
  color: inherit;
  font-size: 1rem;
  font-weight: 500;
  line-height: 1.35;
}

.drama-number,
.drama-page-number,
.drama-page-range {
  font-variant-numeric: tabular-nums;
}

.drama-type-chip {
  display: inline-flex;
  align-items: center;
  border-radius: 999px;
  padding: 0.14rem 0.5rem;
  font-size: 0.75rem;
  font-weight: 600;
  background: rgba(var(--v-theme-on-surface), 0.07);
}

.drama-type-drama {
  background: rgba(124, 77, 196, 0.13);
}

.drama-type-movie {
  background: rgba(54, 124, 202, 0.14);
}

.drama-type-variety {
  background: rgba(214, 138, 38, 0.15);
}

.drama-table .drama-actions-heading {
  text-align: end;
}

.drama-row-actions {
  justify-content: flex-end;
  flex-wrap: wrap;
  gap: 0.15rem;
}

.drama-mobile-label {
  display: none;
}

.drama-pagination {
  flex-wrap: wrap;
  padding: 0.75rem 1rem;
  border-top: 1px solid var(--drama-divider);
  font-size: 0.85rem;
}

.drama-page-size select {
  min-height: 44px;
  padding-inline: 0.5rem;
  border: 1px solid var(--drama-divider);
  border-radius: 0.5rem;
  color: rgb(var(--v-theme-on-surface));
  background: rgb(var(--v-theme-surface));
}

.drama-pager {
  gap: 0.15rem;
}

.drama-dialog.v-card {
  border-radius: 1rem;
}

.drama-dialog-header {
  padding: 1rem 1.25rem;
  border-bottom: 1px solid var(--drama-divider);
}

.drama-dialog-header h2 {
  font-size: 1.35rem;
  line-height: 1.25;
}

.drama-dialog-header p {
  margin: 0.2rem 0 0;
  font-size: 0.875rem;
  overflow-wrap: anywhere;
}

.drama-dialog-header .v-btn {
  flex: none;
}

.drama-dialog-actions {
  justify-content: flex-end;
  padding: 0.75rem 1.25rem;
  border-top: 1px solid var(--drama-divider);
}

.drama-dialog-body {
  overflow-x: hidden;
  background: color-mix(in srgb, rgb(var(--v-theme-surface)), #6276a0 2%);
}

.drama-detail-tabs {
  flex-shrink: 0;
  padding-inline: 0.65rem;
  border-bottom: 1px solid var(--drama-divider);
}

.drama-detail-tabs .v-tab {
  min-width: 5rem;
}

.edit-dot {
  width: 0.42rem;
  height: 0.42rem;
  margin-inline-start: 0.45rem;
  border-radius: 50%;
  background: currentColor;
}

.drama-section-heading,
.drama-section-title {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.55rem;
}

.drama-section-heading {
  justify-content: space-between;
  margin-bottom: 1.1rem;
}

.drama-section-heading h3,
.drama-form-heading h3 {
  margin: 0;
  font-size: 1rem;
  font-weight: 700;
}

.drama-form-heading {
  padding-bottom: 0.85rem;
}

.drama-form-divider {
  margin-block: 1.1rem 1.4rem;
}

.drama-image-fields {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr)) auto;
  align-items: start;
  gap: 0.5rem;
}

.drama-time-input {
  padding: 0.5rem;
  border: 1px solid var(--drama-divider, rgba(0, 0, 0, 0.12));
  border-radius: 0.5rem;
}

:global(.artist-filter-menu .v-list-item-title),
:global(.artist-filter-menu .v-list-item-subtitle),
.artist-filter-menu__title {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

@container (max-width: 700px) {
  .drama-table,
  .drama-table tbody {
    display: block;
  }

  .drama-table thead {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
  }

  .drama-table tbody {
    display: grid;
    gap: 0.7rem;
    padding: 0.75rem;
  }

  .drama-table tbody tr,
  .drama-table tbody tr + tr {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.75rem;
    padding: 0.85rem;
    border: 1px solid var(--drama-divider);
    border-radius: 0.85rem;
  }

  .drama-table tbody th,
  .drama-table tbody td {
    display: block;
    padding: 0;
  }

  .drama-table .drama-identity-cell,
  .drama-table .drama-actions-cell {
    grid-column: 1 / -1;
  }

  .drama-table .drama-actions-cell {
    padding-top: 0.35rem;
    border-top: 1px solid var(--drama-divider);
  }

  .drama-mobile-label {
    display: block;
    margin-bottom: 0.22rem;
  }
}

@container (max-width: 510px) {
  .drama-pagination {
    gap: 0.5rem;
  }

  .drama-pager {
    justify-content: space-between;
    width: 100%;
  }
}

@media (max-width: 599px) {
  .drama-image-fields {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
