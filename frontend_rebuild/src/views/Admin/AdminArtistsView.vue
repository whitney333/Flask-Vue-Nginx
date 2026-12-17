<script setup>
import {ref, onMounted, watch, computed} from "vue";
import axios from "@/axios";
import StatusChip from "@/components/StatusChip.vue"
import FilterCombobox from "@/views/Admin/components/FilterCombobox.vue"

// dropdown list options
const tenantOptions = ref([])
const threadsOption = [true, false]
const pronounsOption = ["C", "F", "M"]
const typeOptions = ["Actor", "Musician"]
const nationOptions = ["Canada", "Hong Kong", "Japan", "Mainland China", "South Korea", "Taiwan", "Thailand", "United States"]
const currentYear = new Date().getFullYear()
const debutYears = Array.from({ length: currentYear - 1950 + 1 }, (_, i) => 1950 + i)
const birthYears = Array.from({ length: currentYear - 1950 + 1 }, (_, i) => 1950 + i)

const pronounsFilters = [
  { title: "Group", value: "C" },
  { title: "Female", value: "F" },
  { title: "Male", value: "M" },
];
const groupLabel = (group) => [group.english_name, group.korean_name].filter(Boolean).join(" / ");
const artistName = (artist) => artist.artist_en_name || artist.artist_kr_name || "Unnamed artist";
const artistInitial = (artist) => (Array.from(artistName(artist).trim())[0] || "—").toUpperCase();
const artistStatus = (artist) => {
  if (artist.is_active === true) return "Active";
  if (artist.is_active === false) return "Inactive";
  return "Unknown";
};

const profileImageFile = ref(null);
const uploading = ref(false)
const artists = ref([]);
const loading = ref(true);
const listError = ref(false);
let listRequestId = 0;
const showDialog = ref(false);
const datePickerMenu = ref(false);
// pagination
const page = ref(1); // current page
const limit = ref(10); // per page limit
const total = ref(0); // total page
const totalPages = computed(() => Math.max(1, Math.ceil(total.value / limit.value)));
const firstResult = computed(() => (page.value - 1) * limit.value + 1);
const lastResult = computed(() => Math.min(page.value * limit.value, total.value));
const paginationOptions = [5, 10, 20, 50];
const changePageSize = (size) => {
  page.value = 1;
  limit.value = size;
};

// edit artist info
const selectedArtist = ref({});
const groupOptions = ref([]);
const groupLoading = ref(false);
const detailLoading = ref(false);
const detailError = ref(false);
let detailRequestId = 0;
const activeSection = ref("basic");
const savingSection = ref(null);
const sectionDrafts = {};
const detailSections = [
  { key: "basic", title: "Basic info" },
  { key: "sns", title: "SNS" },
  { key: "music", title: "Music" },
];
const editSection = ref({
  basic: false,
  sns: false,
  music: false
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

// change artist status
const deleteDialog = ref(false);
const selectedArtistId = ref(null);
const selectedArtistName = ref("");
const selectedArtistStatus = ref(false);
const changingStatus = ref(false);

// add new tenant
const showAddTenantDialog = ref(false);
const formValid = ref(false);
const tenantForm = ref(null);
const submitting = ref(false);
const newTenant = ref({
  tenant_name: '',
  website: '',
  email: ''
})

// add new artist
const showAddDialog = ref(false);
const addingArtist = ref(false);
const birthMenu = ref(false);
const birthPicker = ref(null);
const birthText = ref(""); //for text-field
const emptyArtist = () => ({
  artist_id: "",
  english_name: "",
  korean_name: "",
  debut_year: "",
  nation: "",
  pronouns: "",
  type: [],
  birth: "",
  fandom: "",
  belong_group: [],
  instagram_id: "",
  instagram_user: "",
  threads: "",
  youtube_id: "",
  tiktok_id: "",
  spotify_id: "",
  melon_id: "",
  genie_id: "",
  apple_id: "",
  bilibili_id: "",
  weibo_id: "",
  weibo_supertalk_id: "",
  rednote_id: "",
  tenant_id: "",
  image_url: ""
});

const newArtist = ref(emptyArtist());

// set up adding new artist's birth
const setBirth = (value) => {
  if (!value) return

  let formatted = ""

  if (typeof value === "string") {
    formatted = value.substring(0, 10)
  } else if (value instanceof Date) {
    // return date
    const year = value.getFullYear()
    const month = String(value.getMonth() + 1).padStart(2, "0")
    const day = String(value.getDate()).padStart(2, "0")
    formatted = `${year}-${month}-${day}`
  } else {
    console.error("Unexpected birth value:", value)
    return
  }

  birthText.value = formatted
  newArtist.value.birth = formatted
  birthMenu.value = false
}

// Add a company from the artist creation form.
const submitTenant = async () => {
  if (submitting.value || !tenantForm.value) return;
  submitting.value = true;
  try {
    const { valid } = await tenantForm.value.validate();
    if (!valid) return;
    const { data } = await axios.post("/admin/v1/tenants", {
      tenant_name: newTenant.value.tenant_name,
      website: newTenant.value.website,
      email: newTenant.value.email
    }, {
      headers: { "Content-Type": "application/json" }
    });
    const { id, tenant_name } = data.tenant;
    tenantOptions.value.push({ id, tenant_name });
    tenantOptions.value.sort((a, b) =>
      a.tenant_name.localeCompare(b.tenant_name, "en", { sensitivity: "base" })
    );
    newArtist.value.tenant_id = id;
    cancelTenant();
  } catch (err) {
    showMessage(err.response?.data?.error || "Could not add the company.", "error");
  } finally {
    submitting.value = false;
  }
};

const cancelTenant = () => {
  resetForm()
  showAddTenantDialog.value = false
}

const resetForm = () => {
  newTenant.value = {
    tenant_name: "",
    website: "",
    email: ""
  }
  formValid.value = false
  tenantForm.value?.resetValidation()
}

// fetch all artist
const fetchArtists = async () => {
  const requestId = ++listRequestId;
  loading.value = true;
  listError.value = false;
  const applied = appliedFilters.value;
  try {
    const res = await axios.get(
        `/admin/v1/artists`, {
          params: {
            page: page.value,
            limit: limit.value,
            tenant_id: applied.tenant_id ?? "",
            group_id: applied.group_id ?? "",
            name: applied.english_name,
            korean_name: applied.korean_name,
            type: applied.type ?? "",
            pronouns: applied.pronouns ?? "",
            birth_year: applied.birth_year ?? ""
          }
        }
    )
    if (requestId === listRequestId) {
      artists.value = res.data.data ?? [];
      total.value = res.data.total ?? 0;
    }
  } catch (err) {
    if (requestId === listRequestId) listError.value = true;
    console.error("Error fetching artists:", err);
  } finally {
    if (requestId === listRequestId) loading.value = false;
  }
};

// artist types: chips color style
const typeClass = (t) => {
  switch (t.toLowerCase()) {
    case "actor":
      return "artist-type-actor"
    case "musician":
      return "artist-type-musician"
    default:
      return ""
  }
}

// add new artist
const addArtist = async () => {
  if (addingArtist.value || submitting.value) return;
  if (!newArtist.value.nation?.trim()) {
    showMessage("Choose a nation.", "warning");
    return;
  }

  addingArtist.value = true;
  try {
    const res = await axios.post(
        `/admin/v1/artists`,
        {
          ...newArtist.value,
          weibo_supertalk_id: normalizeValue(newArtist.value.weibo_supertalk_id),
          rednote_id: normalizeValue(newArtist.value.rednote_id)
        }, {
          headers: {
            "Content-Type": "application/json",
          }
        }
    )
    // console.log("n: ", newArtist.value)
    showMessage("Artist added successfully.", "success");
    // close dialog
    showAddDialog.value = false;

    // clean value
    birthText.value = ""
    birthPicker.value = null;
    birthMenu.value = false;
    newArtist.value = emptyArtist();

    fetchArtists();

  } catch (err) {
    if (err.response?.status === 409) {
      showMessage("Artist already exists. Please check artist name, company, pronouns and types.", "error")
    } else if (err.response?.status === 400) {
      showMessage("Please check again.", "warning")
    } else {
      showMessage("Server error. Please try again later.", "error")
    }
  } finally {
    addingArtist.value = false;
  }
}

// view specific artist
const viewArtistDetail = async (artistId) => {
  const requestId = ++detailRequestId;
  detailLoading.value = true;
  detailError.value = false;
  showDialog.value = true;
  selectedArtist.value = {};
  activeSection.value = "basic";
  profileImageFile.value = null;
  datePickerMenu.value = false;
  detailSections.forEach(({ key }) => {
    editSection.value[key] = false;
    delete sectionDrafts[key];
  });

  try {
    const res = await axios.get(`/admin/v1/artists/${artistId}`, {});
    if (requestId === detailRequestId) {
      selectedArtist.value = res.data.data || {};
      detailError.value = !selectedArtist.value.id;
    }
  } catch (err) {
    if (requestId === detailRequestId) detailError.value = true;
    console.error("Fetch artist details failed:", err);
  } finally {
    if (requestId === detailRequestId) detailLoading.value = false;
  }
}

// preprocess none value to null
const normalizeValue = (value) => {
  if (value === "" || value === undefined) return null
  if (value === null) return null
  return value
}

// update artist
const updateArtist = async (section, artistId) => {
  let payload = {}

  //basic info
  if (section === "basic") {
    payload = {
      id: selectedArtist.value.id,
      artist_id: Number(selectedArtist.value.artist_id),
      tenant_id: selectedArtist.value.tenant_id,
      english_name: selectedArtist.value.artist_en_name,
      korean_name: selectedArtist.value.artist_kr_name,
      belong_group: selectedArtist.value.belong_group,
      debut_year: selectedArtist.value.debut ? Number(selectedArtist.value.debut) : null,
      type: selectedArtist.value.type,
      nation: selectedArtist.value.nation,
      pronouns: selectedArtist.value.pronouns,
      fandom: selectedArtist.value.fandom,
      birth: formattedBirth.value,
      image_url: selectedArtist.value.image,
      aliases: selectedArtist.value.aliases,
    }
  }

  //sns info
  if (section === "sns") {
    payload = {
      id: selectedArtist.value.id,
      instagram_id: selectedArtist.value.instagram_id || null,
      instagram_user: selectedArtist.value.instagram_user || null,
      threads: selectedArtist.value.threads != null ? selectedArtist.value.threads : false,
      tiktok_id: selectedArtist.value.tiktok_id || null,
      bilibili_id: normalizeValue(selectedArtist.value.bilibili_id),
      weibo_id: normalizeValue(selectedArtist.value.weibo_id),
      weibo_supertalk_id: normalizeValue(selectedArtist.value.weibo_supertalk_id),
      rednote_id: normalizeValue(selectedArtist.value.rednote_id)
    }
  }

  //music info
  if (section === "music") {
    payload = {
      id: selectedArtist.value.id,
      youtube_id: selectedArtist.value.youtube_id,
      spotify_id: selectedArtist.value.spotify_id,
      apple_id: selectedArtist.value.apple_id,
      melon_id: selectedArtist.value.melon_id,
      genie_id: selectedArtist.value.genie_id
    }
  }
  // console.log("payload: ", payload)
  const res = await axios.patch(
      `/admin/v1/artists/${artistId}/update`,
      payload, {
        headers: {}
      }
  );

  // console.log("revise: ", res.data)
  fetchArtists();
}

const editableFields = {
  basic: ["artist_id", "tenant_id", "tenant_name", "artist_en_name", "artist_kr_name", "belong_group", "debut", "type", "nation", "pronouns", "fandom", "birth", "image", "aliases"],
  sns: ["instagram_id", "instagram_user", "threads", "tiktok_id", "bilibili_id", "weibo_id", "rednote_id", "weibo_supertalk_id"],
  music: ["youtube_id", "spotify_id", "apple_id", "melon_id", "genie_id"],
};

const startEdit = (section) => {
  sectionDrafts[section] = Object.fromEntries(editableFields[section].map((field) => {
    const value = selectedArtist.value[field];
    return [field, Array.isArray(value) ? [...value] : value];
  }));
  editSection.value[section] = true;
};

const saveSection = async (section) => {
  if (savingSection.value || uploading.value) return;
  savingSection.value = section;
  try {
    await updateArtist(section, selectedArtist.value.id);
    editSection.value[section] = false;
    delete sectionDrafts[section];
    showMessage("Artist updated.", "success");
  } catch (err) {
    showMessage("Could not update the artist. Please try again.", "error");
  } finally {
    savingSection.value = null;
  }
};

const cancelSection = (section) => {
  Object.assign(selectedArtist.value, sectionDrafts[section]);
  editSection.value[section] = false;
  delete sectionDrafts[section];
  if (section === "basic") {
    profileImageFile.value = null;
    datePickerMenu.value = false;
  }
};

// open update dialog
const uploadImage = async () => {
  if (!selectedArtist.value || !selectedArtist.value.artist_id) {
    alert("Please add the artist first, then upload the profile image")
    return
  }

  if (!profileImageFile.value) {
    alert("Please choose image")
    return
  }

  const formData = new FormData()
  formData.append("file", profileImageFile.value)
  formData.append("artist_id", selectedArtist.value.artist_id || "")
  formData.append("artist_name", selectedArtist.value.artist_en_name|| "")

  // console.log(selectedArtist.value.artist_id)
  // console.log("artist_name", selectedArtist.value.artist_en_name)

  try {
    uploading.value = true

    const res = await axios.post(
      "/admin/v1/artists/upload/image",
      formData,
        {
          headers: {
            "Content-Type": "multipart/form-data"
          }
        }
    )

    selectedArtist.value.image = res.data.url
    profileImageFile.value = null
  } catch (err) {
    // console.error("Upload failed:", err)
    // console.error("Response:", err.response?.data)
    // console.error("Status:", err.response?.status)

    alert(
        err.response?.data?.error ||
        err.message ||
        "Upload failed"
    )
  } finally {
    uploading.value = false
  }
}

// get tenantList
const getTenantDropDownList = async () => {
  try {
    const res = await axios.get(
        `/admin/v1/tenants/list`, {
          headers: {}
        }
    )
    tenantOptions.value = res.data.data;
    // console.log("to: ", tenantOptions.value)
  } catch (err) {
    console.error("Error fetching tenant list:", err);
  }
}

// open inactive dialog
const openChangeStatusDialog = (artist) => {
  if (typeof artist.is_active !== 'boolean') return;

  selectedArtistId.value = artist.id;
  selectedArtistName.value = artistName(artist);
  selectedArtistStatus.value = artist.is_active;
  deleteDialog.value = true;
}

// confirm change status
const confirmChangeStatus = async () => {
  if (changingStatus.value) return;
  changingStatus.value = true;
  try {
    await axios.patch(`/admin/v1/artists/${selectedArtistId.value}/cancel`,
        {}, {})
    deleteDialog.value = false;
    fetchArtists();
  } catch (err) {
    console.error("Status changed failed:", err);
    showMessage("Could not change the artist status. Please try again.", "error");
  } finally {
    changingStatus.value = false;
  }
}

const getGroupOptions = async () => {
  try {
    groupLoading.value = true

    const response = await axios.get("/admin/v1/artists/groups")
    groupOptions.value = response.data.data || []

  } catch (err) {
    console.error(
        "Failed to get group options:",
        err
    )

    groupOptions.value = []

  } finally {
    groupLoading.value = false
  }
}

const belongGroupNames = computed(() => {
  if (!selectedArtist.value?.belong_group?.length) {
    return "-"
  }

  return selectedArtist.value.belong_group
      .map(id => {
        const group = groupOptions.value.find(
            item => item.id === id
        )

        return group?.english_name
      })
      .filter(Boolean)
      .join(", ")
})

const formatDate = (date) => {
  if (!date) return "-";
  const d = new Date(date);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(
    d.getDate()
  ).padStart(2, "0")}`;
};


const formattedBirth = computed({
  get() {
    const birth = selectedArtist.value.birth;
    if (!birth) return "";

    const date = birth instanceof Date ? birth : new Date(birth);

    // get local date to prevent UTC time flow
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, "0");
    const day = String(date.getDate()).padStart(2, "0");

    return `${year}-${month}-${day}`;
  },
  set(val) {
    selectedArtist.value.birth = val ? new Date(val) : null;
  }
});

const emptyFilters = () => ({
  tenant_id: null,
  group_id: null,
  english_name: "",
  korean_name: "",
  type: null,
  pronouns: null,
  birth_year: null,
});
const filters = ref(emptyFilters());
const appliedFilters = ref(emptyFilters());
const showAdvancedFilters = ref(false);
const advancedFilterCount = computed(() =>
  ["tenant_id", "group_id", "type", "pronouns", "birth_year"].filter((key) => filters.value[key]).length
);
const nameFilters = [
  { key: "english_name", label: "English name", placeholder: "Search English name..." },
  { key: "korean_name", label: "Korean name", placeholder: "Search Korean name..." },
];
const selectFilters = [
  { key: "type", label: "Type", placeholder: "All types", options: typeOptions.map((type) => ({ title: type, value: type })) },
  { key: "pronouns", label: "Pronouns", placeholder: "All pronouns", options: pronounsFilters },
  { key: "birth_year", label: "Birth year", placeholder: "All years", options: birthYears.map((year) => ({ title: year, value: year })) },
];
const tenantFilterOptions = computed(() =>
  tenantOptions.value.map((tenant) => ({ value: tenant.id, label: tenant.tenant_name ?? "" }))
);
const groupFilterOptions = computed(() =>
  groupOptions.value.map((group) => ({ value: group.id, label: groupLabel(group) }))
);
const hasFilters = computed(() => Object.values(appliedFilters.value).some(Boolean));
const canReset = computed(() => hasFilters.value || Object.values(filters.value).some(Boolean));

const onFilterChange = () => {
  page.value = 1;
  appliedFilters.value = {
    ...filters.value,
    english_name: filters.value.english_name?.trim() ?? "",
    korean_name: filters.value.korean_name?.trim() ?? "",
  };
};

const resetFilters = () => {
  filters.value = emptyFilters();
  onFilterChange();
};

onMounted(async () => {
  await Promise.all([getGroupOptions(), fetchArtists(), getTenantDropDownList()]);
});

watch([page, limit, appliedFilters], fetchArtists);

watch(() => selectedArtist.value.tenant_id, (newId) => {
  const tenant = tenantOptions.value.find(t => t.id === newId)
  selectedArtist.value.tenant_name = tenant ? tenant.tenant_name : ''
})

</script>

<template>
  <section class="artist-page" aria-labelledby="artists-title">
    <div class="artist-shell">
      <header class="artist-heading">
        <div class="artist-heading-title">
          <div class="artist-heading-icon" aria-hidden="true"><v-icon icon="mdi-account-group-outline" /></div>
          <div>
            <h1 id="artists-title">Artists</h1>
            <p v-if="!loading && !listError">{{ total.toLocaleString() }} {{ hasFilters ? "matching" : "registered" }} {{ total === 1 ? "artist" : "artists" }}</p>
          </div>
        </div>
        <v-btn color="indigo-darken-2" variant="flat" prepend-icon="mdi-plus" class="text-none artist-add-button" @click="showAddDialog = true">
          Add artist
        </v-btn>
      </header>

      <div class="artist-directory">
        <!-- Outlines use ring-* because Vuetify's .border utility is !important and overrides Tailwind border colors -->
        <form class="grid gap-4 p-4 shadow-[inset_0_-1px_0_#e5e7eb] lg:p-5" aria-label="Filter artists" @submit.prevent="onFilterChange">
          <div class="grid grid-cols-1 items-end gap-3 sm:grid-cols-2 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_auto]">
            <div v-for="field in nameFilters" :key="field.key" class="flex min-w-0 flex-col">
              <label :for="`artist-filter-${field.key}`" class="mb-1 text-sm font-medium text-gray-700">{{ field.label }}</label>
              <div class="relative">
                <span class="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3 text-gray-500" aria-hidden="true">
                  <i class="mdi mdi-magnify text-lg"></i>
                </span>
                <input
                  :id="`artist-filter-${field.key}`"
                  v-model="filters[field.key]"
                  type="text"
                  :placeholder="field.placeholder"
                  class="h-11 w-full rounded-lg pl-10 pr-10 text-sm text-gray-700 ring-1 ring-inset ring-gray-300 transition placeholder:text-gray-500 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                />
                <button
                  v-if="filters[field.key]"
                  type="button"
                  :aria-label="`Clear ${field.label}`"
                  class="absolute inset-y-0 right-2 px-1 text-gray-500 hover:text-gray-700"
                  @click="filters[field.key] = ''"
                >
                  <i class="mdi mdi-close-circle" aria-hidden="true"></i>
                </button>
              </div>
            </div>
            <div class="flex flex-wrap items-center gap-2 sm:col-span-2 lg:col-span-1">
              <button
                type="button"
                class="inline-flex h-11 flex-auto items-center justify-center gap-2 rounded-lg px-4 text-sm font-medium text-gray-700 ring-1 ring-inset ring-gray-300 transition hover:bg-gray-50 focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 sm:flex-none"
                :aria-expanded="showAdvancedFilters"
                aria-controls="artist-advanced-filters"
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
            id="artist-advanced-filters"
            class="grid grid-cols-1 items-end gap-3 sm:grid-cols-2 lg:grid-cols-5"
          >
            <FilterCombobox v-model="filters.tenant_id" label="Company" placeholder="All companies" :options="tenantFilterOptions" />
            <FilterCombobox v-model="filters.group_id" label="Group" placeholder="All groups" :options="groupFilterOptions" :loading="groupLoading" />
            <div v-for="field in selectFilters" :key="field.key" class="flex min-w-0 flex-col">
              <label :for="`artist-filter-${field.key}`" class="mb-1 text-sm font-medium text-gray-700">{{ field.label }}</label>
              <div class="relative">
                <select
                  :id="`artist-filter-${field.key}`"
                  v-model="filters[field.key]"
                  class="h-11 w-full appearance-none rounded-lg pl-3 pr-9 text-sm ring-1 ring-inset ring-gray-300 transition focus:outline-none focus:ring-2 focus:ring-indigo-500"
                  :class="filters[field.key] === null ? 'text-gray-500' : 'text-gray-700'"
                >
                  <option :value="null">{{ field.placeholder }}</option>
                  <option v-for="option in field.options" :key="option.value" :value="option.value" class="text-gray-700">{{ option.title }}</option>
                </select>
                <span class="pointer-events-none absolute inset-y-0 right-3 flex items-center text-gray-500" aria-hidden="true">
                  <i class="mdi mdi-menu-down text-xl"></i>
                </span>
              </div>
            </div>
          </div>
        </form>

        <div v-if="loading" class="artist-list-state" role="status" aria-label="Loading artists">
          <v-skeleton-loader type="list-item-avatar-two-line@4" aria-hidden="true" />
        </div>
        <div v-else-if="listError" class="artist-list-state">
          <v-alert type="error" variant="tonal">Could not load the artist list.</v-alert>
          <v-btn color="indigo-darken-2" variant="tonal" class="text-none" @click="fetchArtists">Retry</v-btn>
        </div>
        <div v-else-if="!artists.length" class="artist-list-state artist-empty-state" role="status">
          <v-icon icon="mdi-account-search-outline" size="28" aria-hidden="true" />
          <p>{{ hasFilters ? "No artists match these filters." : "No artists yet." }}</p>
          <v-btn v-if="hasFilters" color="indigo-darken-2" variant="tonal" class="text-none" @click="resetFilters">Clear filters</v-btn>
          <v-btn v-else color="indigo-darken-2" variant="tonal" class="text-none" @click="showAddDialog = true">Add artist</v-btn>
        </div>
        <table v-else class="artist-table" role="table" aria-label="Artist list">
          <thead role="rowgroup">
            <tr role="row">
              <th scope="col" role="columnheader">Artist</th>
              <th scope="col" role="columnheader">Company</th>
              <th scope="col" role="columnheader">Type</th>
              <th scope="col" role="columnheader">Debut / Birth</th>
              <th scope="col" role="columnheader">Pronouns</th>
              <th scope="col" role="columnheader">Status</th>
              <th scope="col" role="columnheader" class="artist-actions-heading">Actions</th>
            </tr>
          </thead>
          <tbody role="rowgroup">
            <tr v-for="artist in artists" :key="artist.id ?? artist.artist_id" role="row">
              <th scope="row" role="rowheader" class="artist-identity-cell">
                <div class="artist-identity">
                  <v-avatar rounded="lg" size="44" class="artist-avatar">
                    <v-img v-if="artist.image" :src="artist.image" alt="" cover>
                      <template #error>{{ artistInitial(artist) }}</template>
                    </v-img>
                    <span v-else>{{ artistInitial(artist) }}</span>
                  </v-avatar>
                  <div class="artist-name">
                    <strong>{{ artistName(artist) }}</strong>
                    <small v-if="artist.artist_en_name && artist.artist_kr_name" lang="ko" class="artist-korean-name">{{ artist.artist_kr_name }}</small>
                    <small v-if="artist.artist_id" class="artist-number">#{{ artist.artist_id }}</small>
                  </div>
                </div>
              </th>
              <td role="cell">
                <span class="artist-mobile-label" aria-hidden="true">Company</span>
                <span>{{ artist.belong_tenant || "—" }}</span>
              </td>
              <td role="cell">
                <span class="artist-mobile-label" aria-hidden="true">Type</span>
                <div v-if="artist.type?.length" class="artist-type-list">
                  <span v-for="type in artist.type" :key="type" class="artist-type-chip" :class="typeClass(type)">{{ type }}</span>
                </div>
                <span v-else>—</span>
              </td>
              <td role="cell">
                <span class="artist-mobile-label" aria-hidden="true">Debut / Birth</span>
                <div class="artist-dates">
                  <span>{{ artist.debut ?? "—" }}</span>
                  <small>{{ formatDate(artist.birth) }}</small>
                </div>
              </td>
              <td role="cell">
                <span class="artist-mobile-label" aria-hidden="true">Pronouns</span>
                <span>{{ pronounsFilters.find(option => option.value === artist.pronouns)?.title || artist.pronouns || "—" }}</span>
              </td>
              <td role="cell">
                <span class="artist-mobile-label" aria-hidden="true">Status</span>
                <v-chip size="small" variant="tonal" :color="artist.is_active === true ? 'green-darken-2' : 'grey-darken-2'">
                  {{ artistStatus(artist) }}
                </v-chip>
              </td>
              <td role="cell" class="artist-actions-cell">
                <div class="artist-row-actions">
                  <v-btn size="small" color="indigo-darken-2" variant="text" class="text-none" :aria-label="`View ${artistName(artist)}`" @click="viewArtistDetail(artist.id)">View details</v-btn>
                  <v-menu v-if="typeof artist.is_active === 'boolean'" location="bottom end">
                    <template #activator="{ props }">
                      <v-btn v-bind="props" icon="mdi-dots-horizontal" size="small" variant="text" :aria-label="`Actions for ${artistName(artist)}`" />
                    </template>
                    <v-list density="compact" min-width="162">
                      <v-list-item
                          :title="artist.is_active ? 'Deactivate' : 'Activate'"
                          :prepend-icon="artist.is_active ? 'mdi-account-off-outline' : 'mdi-account-check-outline'"
                          @click="openChangeStatusDialog(artist)"
                      />
                    </v-list>
                  </v-menu>
                </div>
              </td>
            </tr>
          </tbody>
        </table>

        <footer v-if="!loading && !listError && (artists.length || page > 1)" class="artist-pagination">
          <label class="artist-page-size">
            <span>Rows per page</span>
            <select :value="limit" @change="changePageSize(Number($event.target.value))">
              <option v-for="size in paginationOptions" :key="size" :value="size">{{ size }}</option>
            </select>
          </label>
          <span v-if="artists.length" class="artist-page-range">{{ firstResult }}–{{ lastResult }} of {{ total }}</span>
          <nav class="artist-pager" aria-label="Artist pages">
            <v-btn icon="mdi-page-first" variant="text" size="small" aria-label="First page" :disabled="page <= 1" @click="page = 1" />
            <v-btn icon="mdi-chevron-left" variant="text" size="small" aria-label="Previous page" :disabled="page <= 1" @click="page--" />
            <span class="artist-page-number" :aria-label="`Page ${page} of ${totalPages}`">{{ page }} / {{ totalPages }}</span>
            <v-btn icon="mdi-chevron-right" variant="text" size="small" aria-label="Next page" :disabled="page >= totalPages" @click="page++" />
            <v-btn icon="mdi-page-last" variant="text" size="small" aria-label="Last page" :disabled="page >= totalPages" @click="page = totalPages" />
          </nav>
        </footer>
      </div>
    </div>

    <!-- open dialog: add new artist -->
    <v-dialog v-model="showAddDialog" max-width="760" scrollable :persistent="addingArtist || submitting" aria-labelledby="add-artist-title">
      <v-card class="artist-dialog">
        <header class="artist-dialog-header">
          <h2 id="add-artist-title">Add artist</h2>
          <v-btn icon="mdi-close" variant="text" aria-label="Close add artist dialog" :disabled="addingArtist || submitting" @click="showAddDialog = false" />
        </header>

        <v-card-text class="artist-dialog-body artist-create-body">
          <!-- Basic Info  -->
          <div class="artist-form-heading">
            <h3 class="text-lg font-semibold">Basic Info</h3>
          </div>
          <v-row dense>
            <v-col cols="12" md="6">
              <v-text-field
                  label="English Name"
                  v-model="newArtist.english_name"
                  variant="underlined"
              />
            </v-col>
            <v-col cols="12" md="6">
              <v-text-field
                  label="Korean Name"
                  v-model="newArtist.korean_name"
                  variant="underlined"
              />
            </v-col>
            <v-col cols="12" md="6">
              <v-select
                  label="Debut Year"
                  v-model="newArtist.debut_year"
                  variant="underlined"
                  :items="debutYears"
              />
            </v-col>
            <v-col cols="12" md="6">
              <v-select
                  label="Type"
                  v-model="newArtist.type"
                  variant="underlined"
                  :items="typeOptions"
                  multiple
              />
            </v-col>
            <v-col cols="12" md="6">
              <v-menu
                  v-model="birthMenu"
                  :close-on-content-click="false"
                  transition="scale-transition"
                  offset-y
                  max-width="290px"
                  min-width="290px"
              >
                <template #activator="{ props }">
                  <v-text-field
                      v-model="birthText"
                      label="Birth"
                      variant="underlined"
                      readonly
                      v-bind="props"
                  />
                </template>
                <v-date-picker
                    v-model="birthPicker"
                    type="date"
                    @update:model-value="setBirth"
                    no-title
                    color="primary"
                    scrollable
                    :max="new Date().toISOString().substr(0, 10)"
                />
              </v-menu>
            </v-col>
            <v-col cols="12" md="6">
              <v-text-field
                  label="Fandom"
                  v-model="newArtist.fandom"
                  variant="underlined"
              />
            </v-col>
            <v-col cols="12">
              <div class="company-select-row">
                <v-autocomplete
                    v-model="newArtist.tenant_id"
                    :items="tenantOptions"
                    label="Company"
                    variant="underlined"
                    item-title="tenant_name"
                    item-value="id"
                />
                <v-btn
                    variant="tonal"
                    color="indigo-darken-2"
                    prepend-icon="mdi-plus"
                    class="text-none"
                    :disabled="showAddTenantDialog || addingArtist"
                    @click="showAddTenantDialog = true"
                >
                  Add company
                </v-btn>
              </div>
            </v-col>
            <!-- add new tenant -->
            <v-col cols="12" v-if="showAddTenantDialog">
              <v-form ref="tenantForm" v-model="formValid" class="company-form" @submit.prevent="submitTenant">
                <v-text-field
                    v-model="newTenant.tenant_name"
                    label="Tenant Name"
                    :rules="[v => !!v || 'Tenant Name is required']"
                    required
                    variant="underlined"
                    :disabled="submitting"
                ></v-text-field>

                <v-text-field
                    v-model="newTenant.website"
                    label="Website"
                    variant="underlined"
                    :disabled="submitting"
                ></v-text-field>

                <v-text-field
                    v-model="newTenant.email"
                    label="Email"
                    variant="outlined"
                    :disabled="submitting"
                    :rules="[v => !v || /.+@.+\..+/.test(v) || 'E-mail must be valid']"
                ></v-text-field>

                <v-btn color="indigo-darken-2"
                       class="mr-3 text-none"
                       type="submit"
                       :loading="submitting"
                       :disabled="!formValid || submitting"
                >
                  Save
                </v-btn>
                <v-btn variant="text" class="text-none"
                       @click="cancelTenant"
                       :disabled="submitting"
                >
                  Cancel
                </v-btn>
              </v-form>
            </v-col>
            <v-col cols="12" md="6">
              <v-select
                  label="Nation (required)"
                  v-model="newArtist.nation"
                  variant="underlined"
                  :items="nationOptions"
              />
            </v-col>
            <v-col cols="12" md="6">
              <v-select
                  label="Pronouns"
                  v-model="newArtist.pronouns"
                  variant="underlined"
                  :items="pronounsOption"
              />
            </v-col>
          </v-row>

          <v-divider class="artist-form-divider" />

          <!-- SNS Info -->
          <div class="artist-form-heading">
            <h3 class="text-lg font-semibold">SNS Accounts</h3>
          </div>
          <v-row dense>
            <v-col cols="12" md="6">
              <v-text-field
                  label="Instagram ID"
                  v-model="newArtist.instagram_id"
                  variant="underlined"
              />
            </v-col>
            <v-col cols="12" md="6">
              <v-text-field
                  label="Instagram User Name"
                  v-model="newArtist.instagram_user"
                  variant="underlined"
              />
            </v-col>
            <v-col cols="12" md="6">
              <v-select
                  label="Threads"
                  v-model="newArtist.threads"
                  variant="underlined"
                  :items="threadsOption"
              />
            </v-col>
            <v-col cols="12" md="6">
              <v-text-field
                  label="TikTok ID"
                  v-model="newArtist.tiktok_id"
                  variant="underlined"
              />
            </v-col>
            <v-col cols="12" md="6">
              <v-text-field
                  label="Bilibili ID"
                  v-model="newArtist.bilibili_id"
                  variant="underlined"
              />
            </v-col>
            <v-col cols="12" md="6">
              <v-text-field
                  label="Weibo ID"
                  v-model="newArtist.weibo_id"
                  variant="underlined"
              />
            </v-col>
            <v-col cols="12" md="6">
              <v-text-field
                  label="Weibo Supertalk ID"
                  v-model.trim="newArtist.weibo_supertalk_id"
                  variant="underlined"
              />
            </v-col>
            <v-col cols="12" md="6">
              <v-text-field
                  label="RedNote ID"
                  v-model.trim="newArtist.rednote_id"
                  variant="underlined"
              />
            </v-col>
          </v-row>

          <v-divider class="artist-form-divider" />

          <!-- Music Info -->
          <div class="artist-form-heading">
            <h3 class="text-lg font-semibold">
              Music
            </h3>
          </div>
          <v-row dense>
            <v-col cols="12" md="6">
              <v-text-field
                  label="YouTube ID"
                  v-model="newArtist.youtube_id"
                  variant="underlined"
              />
            </v-col>
            <v-col cols="12" md="6">
              <v-text-field
                  label="Spotify ID"
                  v-model="newArtist.spotify_id"
                  variant="underlined"
              />
            </v-col>
            <v-col cols="12" md="6">
              <v-text-field
                  label="Apple ID"
                  v-model="newArtist.apple_id"
                  variant="underlined"
              />
            </v-col>
            <v-col cols="12" md="6">
              <v-text-field
                  label="Melon ID"
                  v-model="newArtist.melon_id"
                  variant="underlined"
              />
            </v-col>
            <v-col cols="12" md="6">
              <v-text-field
                  label="Genie ID"
                  v-model="newArtist.genie_id"
                  variant="underlined"
              />
            </v-col>
          </v-row>
        </v-card-text>

        <v-card-actions class="artist-dialog-actions">
          <v-btn variant="text" class="text-none" :disabled="addingArtist || submitting" @click="showAddDialog = false">Cancel</v-btn>
          <v-btn color="indigo-darken-2" variant="flat" class="text-none" :loading="addingArtist" :disabled="addingArtist || submitting" @click="addArtist">Add artist</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
    <!-- Snackbar -->
    <v-snackbar
        v-model="snackbar.show"
        :color="snackbar.color"
        timeout="1500"
        location="top">
      {{ snackbar.message }}
    </v-snackbar>

    <v-dialog v-model="deleteDialog" persistent max-width="420" aria-labelledby="artist-status-title">
      <v-card class="artist-dialog">
        <header class="artist-dialog-header">
          <h2 id="artist-status-title">{{ selectedArtistStatus ? "Deactivate artist?" : "Activate artist?" }}</h2>
        </header>
        <v-card-text>
          <strong>{{ selectedArtistName }}</strong> will be marked as {{ selectedArtistStatus ? "inactive" : "active" }}.
        </v-card-text>
        <v-card-actions class="artist-dialog-actions">
          <v-btn variant="text" class="text-none" :disabled="changingStatus" @click="deleteDialog = false">Cancel</v-btn>
          <v-btn :color="selectedArtistStatus ? 'error' : 'indigo-darken-2'" variant="flat" class="text-none" :loading="changingStatus" @click="confirmChangeStatus">
            {{ selectedArtistStatus ? "Deactivate" : "Activate" }}
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <v-dialog v-model="showDialog" max-width="840" scrollable :persistent="Boolean(savingSection) || uploading" aria-labelledby="artist-detail-title">
      <v-card class="artist-dialog">
        <header class="artist-dialog-header">
          <div class="artist-detail-title">
            <v-avatar v-if="selectedArtist.id" rounded="lg" size="48" class="artist-avatar">
              <v-img v-if="selectedArtist.image" :src="selectedArtist.image" alt="" cover>
                <template #error>{{ artistInitial(selectedArtist) }}</template>
              </v-img>
              <span v-else>{{ artistInitial(selectedArtist) }}</span>
            </v-avatar>
            <div>
              <h2 id="artist-detail-title">{{ selectedArtist.id ? artistName(selectedArtist) : "Artist details" }}</h2>
              <p v-if="selectedArtist.id">{{ [selectedArtist.artist_kr_name !== selectedArtist.artist_en_name ? selectedArtist.artist_kr_name : null, selectedArtist.artist_id ? `#${selectedArtist.artist_id}` : null].filter(Boolean).join(" · ") }}</p>
            </div>
          </div>
          <v-btn icon="mdi-close" variant="text" aria-label="Close artist details" :disabled="Boolean(savingSection) || uploading" @click="showDialog = false" />
        </header>

        <v-tabs v-if="!detailLoading && !detailError" v-model="activeSection" color="indigo-darken-2" class="artist-detail-tabs" show-arrows>
          <v-tab v-for="section in detailSections" :id="`artist-tab-${section.key}`" :key="section.key" :value="section.key" :aria-controls="`artist-panel-${section.key}`" class="text-none">
            {{ section.title }}
            <span v-if="editSection[section.key]" class="edit-dot" aria-label="Editing" />
          </v-tab>
        </v-tabs>

        <v-card-text class="artist-dialog-body">
          <v-skeleton-loader v-if="detailLoading" type="heading, paragraph, paragraph" role="status" aria-label="Loading artist details" />
          <v-alert v-else-if="detailError" type="error" variant="tonal">Could not load the artist details.</v-alert>

          <div v-else>
            <section v-show="activeSection === 'basic'" id="artist-panel-basic" role="tabpanel" aria-labelledby="artist-tab-basic">
              <div class="artist-section-heading">
                <div class="artist-section-title">
                  <h3>Basic info</h3>
                  <StatusChip :edit="editSection.basic"/>
                </div>
                <!-- StatusChip & edit icon -->
                <div class="flex gap-2">
                  <v-btn
                      v-if="!editSection.basic"
                      prepend-icon="mdi-pencil-outline"
                      variant="tonal"
                      color="indigo-darken-2"
                      class="text-none"
                      :disabled="Boolean(savingSection) || uploading"
                      @click="startEdit('basic')"
                  >
                    Edit
                  </v-btn>

                  <div v-if="editSection.basic" class="flex gap-2">
                    <v-btn variant="text" class="text-none" :disabled="Boolean(savingSection) || uploading" @click="cancelSection('basic')">Cancel</v-btn>
                    <v-btn color="indigo-darken-2" variant="flat" class="text-none" :loading="savingSection === 'basic'" :disabled="Boolean(savingSection) || uploading" @click="saveSection('basic')">Save</v-btn>
                  </div>
                </div>
              </div>
              <!-- Basic Info Content -->
              <div>
                <v-row dense>
                  <v-col cols="12" md="6">
                    <v-text-field
                        v-model="selectedArtist.artist_id"
                        label="Artist ID"
                        variant="underlined"
                        :readonly="!editSection.basic || Boolean(savingSection)"
                    />
                  </v-col>
                  <v-col cols="12" md="6">
                    <template v-if="!editSection.basic">
                      <!-- View Mode -->
                      <v-text-field
                          v-model="selectedArtist.tenant_name"
                          label="Company"
                          variant="underlined"
                          :readonly="!editSection.basic || Boolean(savingSection)"
                      />
                    </template>
                    <template v-else>
                      <!-- Edit Mode -->
                      <v-select
                          v-model="selectedArtist.tenant_id"
                          :items="tenantOptions"
                          label="Company"
                          variant="underlined"
                          dense
                          item-title="tenant_name"
                          item-value="id"
                      />
                    </template>
                  </v-col>
                  <v-col cols="12" md="6">
                    <v-text-field
                        v-model="selectedArtist.artist_en_name"
                        label="English Name"
                        variant="underlined"
                        :readonly="!editSection.basic || Boolean(savingSection)"
                    />
                  </v-col>
                  <v-col cols="12" md="6">
                    <v-text-field
                        v-model="selectedArtist.artist_kr_name"
                        label="Korean Name"
                        variant="underlined"
                        :readonly="!editSection.basic || Boolean(savingSection)"
                    />
                  </v-col>
                  <v-col cols="12" md="12">
                    <template v-if="!editSection.basic">
                      <!-- View Mode -->
                      <v-text-field
                          :model-value="belongGroupNames"
                          label="Belong Groups"
                          variant="underlined"
                          readonly
                      />
                    </template>
                    <template v-else>
                      <!-- Edit Mode -->
                      <v-autocomplete
                          v-model="selectedArtist.belong_group"
                          :items="groupOptions"
                          item-title="english_name"
                          item-value="id"
                          label="Belong Groups"
                          multiple
                          chips
                          closable-chips
                          :loading="groupLoading"
                      />
                    </template>
                  </v-col>
                  <v-col cols="12" md="12">
                    <template v-if="!editSection.basic">
                      <!-- View Mode -->
                      <v-combobox
                          v-model="selectedArtist.aliases"
                          label="Aliases"
                          multiple
                          chips
                          variant="underlined"
                          readonly
                      />
                    </template>
                    <template v-else>
                      <!-- Edit Mode -->
                      <v-combobox
                          v-model="selectedArtist.aliases"
                          label="Aliases"
                          multiple
                          chips
                          variant="underlined"
                          closable-chips
                          hint="Press Enter to add"
                          persistent-hint
                          clearable
                      />
                    </template>
                  </v-col>
                  <v-col cols="12" md="3">
                    <v-select
                        v-model="selectedArtist.debut"
                        :items="debutYears"
                        label="Debut Year"
                        variant="underlined"
                        :readonly="!editSection.basic || Boolean(savingSection)"
                    />
                  </v-col>
                  <v-col cols="12" md="3">
                    <v-select
                        v-model="selectedArtist.type"
                        :items="typeOptions"
                        label="Type"
                        multiple
                        variant="underlined"
                        :readonly="!editSection.basic || Boolean(savingSection)"
                    />
                  </v-col>
                  <v-col cols="12" md="3">
                    <v-select
                        v-model="selectedArtist.nation"
                        :items="nationOptions"
                        label="Nation"
                        variant="underlined"
                        :readonly="!editSection.basic || Boolean(savingSection)"
                    />
                  </v-col>
                  <v-col cols="12" md="3">
                    <v-tooltip location="top" open-delay="300">
                      <template #activator="{ props }">
                        <v-select
                            v-model="selectedArtist.pronouns"
                            :items="pronounsOption"
                            label="Pronouns"
                            variant="underlined"
                            v-bind="props"
                            :readonly="!editSection.basic || Boolean(savingSection)"
                        />
                      </template>
                      <span>C for groups, F for female, M for male</span>
                    </v-tooltip>
                  </v-col>
                  <v-col cols="12" md="6">
                    <v-menu v-model="datePickerMenu"
                            :close-on-content-click="false"
                            transition="scale-transition"
                            offset-y>
                      <template #activator="{ props }">
                        <v-text-field
                            v-model="formattedBirth"
                            label="Birth"
                            :readonly="!editSection.basic || Boolean(savingSection)"
                            variant="underlined"
                            v-bind="editSection.basic ? props : {}"
                        />
                      </template>
                      <v-date-picker
                          v-model="selectedArtist.birth"
                          :return-value.sync="selectedArtist.birth"
                          type="date"
                          @input="datePickerMenu = false"
                          no-title
                          color="primary"
                          scrollable
                          :max="new Date().toISOString().substr(0, 10)"
                      />
                    </v-menu>
                  </v-col>
                  <v-col cols="12" md="6">
                    <v-text-field
                        v-model="selectedArtist.fandom"
                        label="Fandom"
                        variant="underlined"
                        :readonly="!editSection.basic || Boolean(savingSection)"
                    />
                  </v-col>
                  <v-col cols="12" md="12">
                    <template v-if="!editSection.basic">
                      <!-- View Mode -->
                      <v-text-field
                          v-model="selectedArtist.image"
                          label="Profile Image"
                          variant="underlined"
                          readonly
                      />
                    </template>
                    <template v-else>
                      <!-- Edit Mode -->
                      <div class="artist-image-fields">
                        <v-text-field
                            v-model="selectedArtist.image"
                            label="Profile Image URL"
                            variant="underlined"
                            readonly
                            class="flex-1"
                        />
                        <!-- Local File -->
                        <v-file-input
                            v-model="profileImageFile"
                            accept="image/*"
                            label="Choose Image"
                            prepend-icon="mdi-image"
                            density="comfortable"
                            :multiple="false"
                            show-size
                            class="flex-1"
                        />

                        <!-- Upload Btn -->
                        <v-btn
                            color="indigo"
                            @click="uploadImage"
                            :disabled="!profileImageFile || uploading"
                            :loading="uploading"
                        >
                          Upload
                        </v-btn>
                      </div>
                    </template>
                  </v-col>
                </v-row>
              </div>
            </section>

            <section v-show="activeSection === 'sns'" id="artist-panel-sns" role="tabpanel" aria-labelledby="artist-tab-sns">
              <div class="artist-section-heading">
                <div class="artist-section-title">
                  <h3>SNS accounts</h3>
                  <StatusChip :edit="editSection.sns"/>
                </div>
                <!-- StatusChip & edit icon -->
                <div class="flex gap-2">
                  <v-btn
                      v-if="!editSection.sns"
                      prepend-icon="mdi-pencil-outline"
                      variant="tonal"
                      color="indigo-darken-2"
                      class="text-none"
                      :disabled="Boolean(savingSection) || uploading"
                      @click="startEdit('sns')"
                  >
                    Edit
                  </v-btn>

                  <div v-if="editSection.sns" class="flex gap-2">
                    <v-btn variant="text" class="text-none" :disabled="Boolean(savingSection) || uploading" @click="cancelSection('sns')">Cancel</v-btn>
                    <v-btn color="indigo-darken-2" variant="flat" class="text-none" :loading="savingSection === 'sns'" :disabled="Boolean(savingSection) || uploading" @click="saveSection('sns')">Save</v-btn>
                  </div>
                </div>
              </div>

              <!-- SNS Info Content -->
              <div>
                <v-row dense>
                  <v-col cols="12" md="6">
                    <v-text-field
                        v-model="selectedArtist.instagram_id"
                        label="Instagram ID"
                        variant="underlined"
                        :readonly="!editSection.sns || Boolean(savingSection)"
                    />
                  </v-col>
                  <v-col cols="12" md="6">
                    <v-text-field
                        v-model="selectedArtist.instagram_user"
                        label="Instagram User Name"
                        variant="underlined"
                        :readonly="!editSection.sns || Boolean(savingSection)"
                    />
                  </v-col>
                  <v-col cols="12" md="6">
                    <v-select
                        v-model="selectedArtist.threads"
                        :items="threadsOption"
                        label="Threads"
                        variant="underlined"
                        :readonly="!editSection.sns || Boolean(savingSection)"
                    />
                  </v-col>
                  <v-col cols="12" md="6">
                    <v-text-field
                        v-model="selectedArtist.tiktok_id"
                        label="Tiktok ID"
                        variant="underlined"
                        :readonly="!editSection.sns || Boolean(savingSection)"
                    />
                  </v-col>
                  <v-col cols="12" md="6">
                    <v-text-field
                        v-model="selectedArtist.bilibili_id"
                        label="Bilibili ID"
                        variant="underlined"
                        :readonly="!editSection.sns || Boolean(savingSection)"
                    />
                  </v-col>
                  <v-col cols="12" md="6">
                    <v-text-field
                        v-model="selectedArtist.weibo_id"
                        label="Weibo ID"
                        variant="underlined"
                        :readonly="!editSection.sns || Boolean(savingSection)"
                    />
                  </v-col>
                  <v-col cols="12" md="6">
                    <v-text-field
                        v-model.trim="selectedArtist.weibo_supertalk_id"
                        label="Weibo Supertalk ID"
                        variant="underlined"
                        :readonly="!editSection.sns || Boolean(savingSection)"
                    />
                  </v-col>
                  <v-col cols="12" md="6">
                    <v-text-field
                        v-model.trim="selectedArtist.rednote_id"
                        label="RedNote ID"
                        variant="underlined"
                        :readonly="!editSection.sns || Boolean(savingSection)"
                    />
                  </v-col>
                </v-row>
              </div>
            </section>

            <section v-show="activeSection === 'music'" id="artist-panel-music" role="tabpanel" aria-labelledby="artist-tab-music">
              <div class="artist-section-heading">
                <div class="artist-section-title">
                  <h3>Music platforms</h3>
                  <StatusChip :edit="editSection.music"/>
                </div>
                <!-- StatusChip & edit icon -->
                <div class="flex gap-2">
                  <v-btn
                      v-if="!editSection.music"
                      prepend-icon="mdi-pencil-outline"
                      variant="tonal"
                      color="indigo-darken-2"
                      class="text-none"
                      :disabled="Boolean(savingSection) || uploading"
                      @click="startEdit('music')"
                  >
                    Edit
                  </v-btn>

                  <div v-if="editSection.music" class="flex gap-2">
                    <v-btn variant="text" class="text-none" :disabled="Boolean(savingSection) || uploading" @click="cancelSection('music')">Cancel</v-btn>
                    <v-btn color="indigo-darken-2" variant="flat" class="text-none" :loading="savingSection === 'music'" :disabled="Boolean(savingSection) || uploading" @click="saveSection('music')">Save</v-btn>
                  </div>
                </div>
              </div>
              <!-- Music Info Content -->
              <div>
                <v-row dense>
                  <v-col cols="12" md="6">
                    <v-text-field
                        v-model="selectedArtist.youtube_id"
                        label="YouTube ID"
                        variant="underlined"
                        :readonly="!editSection.music || Boolean(savingSection)"
                    />
                  </v-col>
                  <v-col cols="12" md="6">
                    <v-text-field
                        v-model="selectedArtist.spotify_id"
                        label="Spotify ID"
                        variant="underlined"
                        :readonly="!editSection.music || Boolean(savingSection)"
                    />
                  </v-col>
                   <v-col cols="12" md="6">
                    <v-text-field
                        v-model="selectedArtist.apple_id"
                        label="Apple ID"
                        variant="underlined"
                        :readonly="!editSection.music || Boolean(savingSection)"
                    />
                  </v-col>
                  <v-col cols="12" md="6">
                    <v-text-field
                        v-model="selectedArtist.melon_id"
                        label="Melon ID"
                        variant="underlined"
                        :readonly="!editSection.music || Boolean(savingSection)"
                    />
                  </v-col>
                  <v-col cols="12" md="6">
                    <v-text-field
                        v-model="selectedArtist.genie_id"
                        label="Genie ID"
                        variant="underlined"
                        :readonly="!editSection.music || Boolean(savingSection)"
                    />
                  </v-col>
                </v-row>
              </div>
            </section>
          </div>
        </v-card-text>
      </v-card>
    </v-dialog>
  </section>
</template>

<style scoped>
.artist-page,
.artist-dialog {
  --artist-divider: rgba(var(--v-theme-on-surface), 0.12);
  --artist-muted: rgba(var(--v-theme-on-surface), 0.7);
  --artist-tint: rgba(99, 102, 241, 0.12);
}

.artist-page {
  min-height: 100%;
  padding: clamp(1rem, 3vw, 2.5rem);
  background: color-mix(in srgb, rgb(var(--v-theme-background)), #6276a0 5%);
  color: rgb(var(--v-theme-on-background));
}

.artist-shell {
  max-width: 90rem;
  margin-inline: auto;
  container-type: inline-size;
}

.artist-heading,
.artist-pagination,
.artist-dialog-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
}

.artist-heading {
  flex-wrap: wrap;
  margin-block-end: 1.4rem;
}

.artist-heading h1,
.artist-dialog-header h2 {
  margin: 0;
  font-weight: 750;
  letter-spacing: -0.03em;
  overflow-wrap: anywhere;
}

.artist-heading h1 {
  font-size: clamp(1.75rem, 4vw, 2.5rem);
  line-height: 1.15;
}

.artist-directory {
  border: 1px solid var(--artist-divider);
  border-radius: 1.15rem;
  border-top: 3px solid #5252bd;
  background: rgb(var(--v-theme-surface));
  color: rgb(var(--v-theme-on-surface));
  box-shadow: 0 2px 10px rgba(15, 23, 42, 0.06);
}

.artist-row-actions,
.artist-pager,
.artist-page-size,
.artist-identity,
.artist-detail-title {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.artist-heading .v-btn,
.artist-row-actions .v-btn,
.artist-pager .v-btn,
.artist-dialog-actions .v-btn {
  min-height: 44px;
}

.artist-list-state {
  display: grid;
  justify-items: start;
  gap: 0.75rem;
  padding: 1.25rem;
}

.artist-list-state .v-skeleton-loader {
  width: 100%;
}

.artist-table {
  width: 100%;
  border-collapse: collapse;
  text-align: start;
  font-size: 0.875rem;
}

.artist-table th,
.artist-table td {
  padding: 0.8rem clamp(0.45rem, 1.25cqw, 1rem);
  text-align: start;
  overflow-wrap: anywhere;
}

.artist-table thead {
  background: rgba(var(--v-theme-on-surface), 0.035);
}

.artist-table thead th,
.artist-mobile-label {
  color: var(--artist-muted);
  font-size: 0.77rem;
  font-weight: 650;
}

.artist-table tbody tr + tr {
  border-top: 1px solid var(--artist-divider);
}

.artist-identity,
.artist-detail-title {
  gap: 0.7rem;
  min-width: 0;
}

.artist-avatar {
  flex: none;
  background: var(--artist-tint);
  color: rgb(var(--v-theme-on-surface));
  font-weight: 700;
}

.artist-name,
.artist-dates {
  display: grid;
  gap: 0.12rem;
  min-width: 0;
}

.artist-name strong {
  font-size: 0.95rem;
  line-height: 1.25;
}

.artist-name small,
.artist-dates small,
.artist-page-range,
.artist-page-size,
.artist-dialog-header p {
  color: var(--artist-muted);
  font-weight: 400;
}

.artist-name .artist-korean-name {
  color: inherit;
  font-size: 1rem;
  font-weight: 500;
  line-height: 1.35;
}

.artist-number,
.artist-page-number,
.artist-page-range {
  font-variant-numeric: tabular-nums;
}

.artist-type-list {
  display: flex;
  flex-wrap: wrap;
  gap: 0.3rem;
}

.artist-type-chip {
  display: inline-flex;
  align-items: center;
  border-radius: 999px;
  padding: 0.14rem 0.5rem;
  font-size: 0.75rem;
  font-weight: 600;
}

.artist-type-chip {
  background: rgba(var(--v-theme-on-surface), 0.07);
}

.artist-type-actor {
  background: rgba(124, 77, 196, 0.13);
}

.artist-type-musician {
  background: rgba(54, 124, 202, 0.14);
}

.artist-table .artist-actions-heading {
  text-align: end;
}

.artist-row-actions {
  justify-content: flex-end;
  flex-wrap: wrap;
  gap: 0.15rem;
}

.artist-mobile-label {
  display: none;
}

.artist-pagination {
  flex-wrap: wrap;
  padding: 0.75rem 1rem;
  border-top: 1px solid var(--artist-divider);
  font-size: 0.85rem;
}

.artist-page-size select {
  min-height: 44px;
  padding-inline: 0.5rem;
  border: 1px solid var(--artist-divider);
  border-radius: 0.5rem;
  color: rgb(var(--v-theme-on-surface));
  background: rgb(var(--v-theme-surface));
}

.artist-pager {
  gap: 0.15rem;
}

.artist-dialog.v-card {
  border-radius: 1rem;
}

.artist-dialog-header {
  padding: 1rem 1.25rem;
  border-bottom: 1px solid var(--artist-divider);
}

.artist-dialog-header h2 {
  font-size: 1.35rem;
  line-height: 1.25;
}

.artist-dialog-header p {
  margin: 0.2rem 0 0;
  font-size: 0.875rem;
  overflow-wrap: anywhere;
}

.artist-dialog-actions {
  justify-content: flex-end;
  padding: 0.75rem 1.25rem;
  border-top: 1px solid var(--artist-divider);
}

.artist-dialog-body {
  overflow-x: hidden;
}

.artist-detail-tabs {
  flex-shrink: 0;
  border-bottom: 1px solid var(--artist-divider);
}

.edit-dot {
  width: 0.42rem;
  height: 0.42rem;
  margin-inline-start: 0.45rem;
  border-radius: 50%;
  background: currentColor;
}

.company-select-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: start;
  gap: 0.65rem;
}

.company-select-row .v-btn {
  margin-top: 0.375rem;
  min-height: 44px;
}

.company-form {
  padding: 1rem;
  border: 1px solid var(--artist-divider);
  border-radius: 0.75rem;
}

.artist-image-fields {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr)) auto;
  align-items: start;
  gap: 0.5rem;
}

@container (max-width: 830px) {
  .artist-table,
  .artist-table tbody {
    display: block;
  }

  .artist-table thead {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
  }

  .artist-table tbody {
    display: grid;
    gap: 0.7rem;
    padding: 0.75rem;
  }

  .artist-table tbody tr,
  .artist-table tbody tr + tr {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.75rem;
    padding: 0.85rem;
    border: 1px solid var(--artist-divider);
    border-radius: 0.85rem;
  }

  .artist-table tbody th,
  .artist-table tbody td {
    display: block;
    padding: 0;
  }

  .artist-table .artist-identity-cell,
  .artist-table .artist-actions-cell {
    grid-column: 1 / -1;
  }

  .artist-table .artist-actions-cell {
    padding-top: 0.35rem;
    border-top: 1px solid var(--artist-divider);
  }

  .artist-mobile-label {
    display: block;
    margin-bottom: 0.22rem;
  }
}

@container (max-width: 510px) {
  .artist-pager {
    margin-inline-start: auto;
  }
}

@media (max-width: 599px) {
  .company-select-row,
  .artist-image-fields {
    grid-template-columns: minmax(0, 1fr);
  }
}

.artist-heading-title {
  display: flex;
  align-items: center;
  gap: 0.85rem;
}

.artist-heading-title p {
  margin-block: 0.25rem 0;
  color: var(--artist-muted);
  font-size: 0.875rem;
}

.artist-heading-icon {
  display: grid;
  place-items: center;
  width: 3rem;
  height: 3rem;
  border: 1px solid var(--artist-divider);
  border-radius: 0.85rem;
  background: var(--artist-tint);
}

.artist-add-button {
  border-radius: 0.65rem;
}

.artist-table tbody tr:hover,
.artist-table tbody tr:focus-within {
  background: rgba(var(--v-theme-on-surface), 0.026);
}

.artist-table tbody tr {
  transition: background-color 140ms ease;
}

.artist-empty-state {
  min-height: 13rem;
  align-content: center;
  justify-items: center;
  color: var(--artist-muted);
  text-align: center;
}

.artist-section-heading,
.artist-section-title {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.55rem;
}

.artist-section-heading {
  justify-content: space-between;
  margin-bottom: 1.1rem;
}

.artist-section-heading h3,
.artist-form-heading h3 {
  margin: 0;
  font-size: 1rem;
  font-weight: 700;
}

.artist-form-heading {
  padding-bottom: 0.85rem;
}

.artist-form-divider {
  margin-block: 1.1rem 1.4rem;
}

.artist-create-body,
.artist-dialog-body {
  background: color-mix(in srgb, rgb(var(--v-theme-surface)), #6276a0 2%);
}

.artist-detail-tabs {
  padding-inline: 0.65rem;
}

.artist-detail-tabs .v-tab {
  min-width: 5rem;
}

.artist-dialog-header .v-btn {
  flex: none;
}

@container (max-width: 510px) {
  .artist-pagination {
    gap: 0.5rem;
  }

  .artist-pager {
    justify-content: space-between;
    width: 100%;
    margin-inline-start: 0;
  }
}
</style>
