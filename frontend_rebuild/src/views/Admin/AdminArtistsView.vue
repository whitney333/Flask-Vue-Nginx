<script setup>
import {ref, onMounted, watch, computed} from "vue";
import axios from "@/axios";
import {useUserStore} from "@/stores/user.js";
import {useAuthStore} from "@/stores/auth.js";
import StatusChip from "@/components/StatusChip.vue"

// dropdown list options
const tenantOptions = ref([])
const threadsOption = [true, false]
const pronounsOption = ["C", "F", "M"]
const typeOptions = ["Actor", "Musician"]
const nationOptions = ["Canada", "Hong Kong", "Japan", "Mainland China", "South Korea", "Taiwan", "Thailand", "United States"]
const currentYear = new Date().getFullYear()
const debutYears = Array.from({ length: currentYear - 1950 + 1 }, (_, i) => 1950 + i)
const birthYears = Array.from({ length: currentYear - 1950 + 1 }, (_, i) => 1950 + i)

// belong group options
const groupDropdownOpen = ref(false);
const isTypingGroup = ref(false);
const groupQuery = ref("");

const selectedFilterGroup = computed(() =>
  groupOptions.value.find((group) => group.id === filters.value.group_id)
);

const formatGroupLabel = (group) =>
  group ? `${group.english_name}${group.korean_name ? ` (${group.korean_name})` : ""}` : "";

// 輸入中顯示 groupQuery；未輸入時若已選 group 則顯示已選名稱
const groupDisplayValue = computed(() => {
  if (isTypingGroup.value) return groupQuery.value;
  return formatGroupLabel(selectedFilterGroup.value);
});

const openGroupDropdown = () => {
  groupDropdownOpen.value = true;
  // 點擊輸入框準備搜尋時，若原本有選中 group，可清空讓使用者直接打字篩選
  if (!isTypingGroup.value && selectedFilterGroup.value) {
    groupQuery.value = "";
    isTypingGroup.value = true;
  }
};

const toggleGroupDropdown = () => {
  if (groupDropdownOpen.value) {
    closeGroupDropdown();
  } else {
    groupDropdownOpen.value = true;
    groupQuery.value = "";
    isTypingGroup.value = true;
  }
};

const onGroupInput = (val) => {
  groupQuery.value = val;
  isTypingGroup.value = true;
  groupDropdownOpen.value = true;

  // 若使用者把文字清空，同步清除 group_id
  if (!val.trim()) {
    filters.value.group_id = "";
  }
};

const selectFilterGroup = (groupId) => {
  filters.value.group_id = groupId;
  groupQuery.value = "";
  isTypingGroup.value = false;
  groupDropdownOpen.value = false;
};

const closeGroupDropdown = () => {
  groupDropdownOpen.value = false;
  isTypingGroup.value = false;
  groupQuery.value = "";
};

const handleGroupFocusOut = (event) => {
  if (!event.currentTarget.contains(event.relatedTarget)) {
    closeGroupDropdown();
  }
};

const profileImageFile = ref(null);
const uploading = ref(false)
const artists = ref([]);
const loading = ref(false);
const userStore = useUserStore();
const authStore = useAuthStore();
const showDialog = ref(false);
const datePickerMenu = ref(false);
// pagination
const page = ref(1); // current page
const limit = ref(10); // per page limit
const total = ref(0); // total page
const totalPages = computed(() => Math.ceil(total.value / limit.value));

// edit artist info
const showEditDialog = ref(false);
const selectedArtist = ref({});
const groupOptions = ref([]);
const groupLoading = ref(false);
const detailLoading = ref(false);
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
const birthMenu = ref(false);
const birthPicker = ref(null);
const birthText = ref(""); //for text-field
const newArtist = ref({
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
  tenant_id: "",
  image_url: ""
});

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

// if tenant not exists, add new tenant
const submitTenant = async () => {
  if (tenantForm.value.validate()) {
    submitting.value = true;
    loading.value = true;
    try {
      const res = await axios.post(
          `/admin/v1/tenants`,
          {
            tenant_name: newTenant.value.tenant_name,
            website: newTenant.value.website,
            email: newTenant.value.email
          },
          {
            headers: {
              "Content-Type": "application/json",
            }
          }
      )

      const createdTenant = res.data.tenant
      // ✅ 1. 立刻更新 dropdown
      tenantOptions.value.push(createdTenant)

      // ✅ 2. 維持字母排序（如果你原本有排序）
      tenantOptions.value.sort((a, b) =>
        a.tenant_name.localeCompare(b.tenant_name, "en", {
          sensitivity: "base"
        })
      )

      // ✅ 3.（加分）自動選中新 tenant
      selectedTenant.value = createdTenant.tenant_id

      // clean out the form
      resetForm()

      // hide fields after inserting new tenant
      showAddTenantDialog.value = false
    } catch (err) {
      console.error(err)
    } finally {
      loading.value = false
      submitting.value = false
    }
  }
}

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
  tenantForm.value.resetValidation()
}

// fetch all artist
const fetchArtists = async () => {
  loading.value = true;
  try {
    const res = await axios.get(
        `/admin/v1/artists`, {
          params: {
            page: page.value,
            limit: limit.value,
            tenant_id: filters.value.tenant_id,
            group_id: filters.value.group_id,
            name: filters.value.english_name,
            korean_name: filters.value.korean_name,
            type: filters.value.type,
            pronouns: filters.value.pronouns,
            birth_year: filters.value.birth_year
          }
        }
    )
    artists.value = res.data.data;
    total.value = res.data.total;
    // console.log("res: ", res.data.data)

  } catch (err) {
    console.error("Error fetching artists:", err);
  } finally {
    loading.value = false;
  }
};

// artist types: chips color style
const typeClass = (t) => {
  switch (t.toLowerCase()) {
    case "actor":
      return "bg-purple-100 text-purple-800"
    case "musician":
      return "bg-blue-100 text-blue-800"
    default:
      return "bg-gray-100 text-gray-700"
  }
}

// add new artist
const addArtist = async () => {
  loading.value = true;
  try {
    const res = await axios.post(
        `/admin/v1/artists`,
        newArtist.value, {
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
    newArtist.value = {}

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
    loading.value = false
  }
}

// view specific artist
const viewArtistDetail = async (artistId) => {
  // console.log("Clicked row:", artistId);
  showDialog.value = true;
  detailLoading.value = true;
  selectedArtist.value = {};

  try {
    const res = await axios.get(
        `/admin/v1/artists/${artistId}`,
        {}
    );

    selectedArtist.value = res.data.data || {};
  } catch (err) {
    console.error("Fetch artist details failed:", err);
  } finally {
    loading.value = false;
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
  try {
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
        debut_year: Number(selectedArtist.value.debut ),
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
        weibo_id: normalizeValue(selectedArtist.value.weibo_id)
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
  } catch (err) {
    console.error("Update failed:", err);
  }
}

const startEdit = (section) => {
  editSection.value[section] = true;
};

const saveSection = async (section) => {
  try {
    const artistId = selectedArtist.value.id;
    // console.log("artistId: ", artistId)
    await updateArtist(section, artistId);
    editSection.value[section] = false;
    // console.log(`${section} saved`);
  } catch (err) {
    console.error("Save failed", err);
  }
};

const cancelSection = (section) => {
  // TODO: restore backup
  editSection.value[section] = false;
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

const getTenantName = (tenantId) => {
  const tenant = tenantOptions.value.find(t => t.id === tenantId);
  return tenant ? tenant.tenant_name : '';
};

// get tenantList
const getTenantDropDownList = async () => {
  loading.value = true;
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
  } finally {
    loading.value = false;
  }
}

// open inactive dialog
const openChangeStatusDialog = (artist) => {
  if (artist.is_active === null) return

  selectedArtistId.value = artist.id;
  selectedArtistName.value = artist.artist_en_name;
  deleteDialog.value = true;
}

// confirm change status
const confirmChangeStatus = async () => {
  try {
    await axios.patch(`/admin/v1/artists/${selectedArtistId.value}/cancel`,
        {}, {})
    deleteDialog.value = false;
    fetchArtists();
  } catch (err) {
    console.error("Status changed failed:", err);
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

// filters
const filters = ref({
  tenant_id: "",
  group_id: "",
  english_name: "",
  korean_name: "",
  type: "",
  pronouns: "",
  birth_year: ""
});

const onFilterChange = () => {
  page.value = 1;
  fetchArtists()
};

const resetFilters = () => {
  filters.value.tenant_id = "";
  filters.value.english_name = "";
  filters.value.korean_name = "";
  filters.value.type = "";
  filters.value.pronouns = "";
  filters.value.birth_year = "";
  filters.value.group_id = "";
  groupQuery.value = "";
  isTypingGroup.value = false;
  page.value = 1
  fetchArtists()
}

// company name filter
const companyFilter = (item, queryText, itemText) => {
  if (!itemText) return false;

  const text = itemText.toString().toLowerCase();
  const query = queryText.toString().toLowerCase();

  return text.includes(query);
};

const filteredGroupOptions = computed(() => {
  const query = groupQuery.value.trim();

  if (!query) return groupOptions.value;

  return groupOptions.value.filter((group) => {
    const groupName = group.korean_name
      ? `${group.english_name ?? ''} (${group.korean_name})`
      : group.english_name ?? '';

    return companyFilter(group, query, groupName);
  });
});

onMounted(async () => {
  await getGroupOptions();
  await fetchArtists();
  await getTenantDropDownList();
});

watch([page, limit], () => {
  fetchArtists();
});

watch(() => selectedArtist.value.tenant_id, (newId) => {
  const tenant = tenantOptions.value.find(t => t.id === newId)
  selectedArtist.value.tenant_name = tenant ? tenant.tenant_name : ''
})

</script>

<template>
  <div class="p-6 bg-gray-50 min-h-screen">
    <!-- Header -->
    <div class="flex justify-between items-center mb-6">
      <h2 class="text-2xl font-semibold text-gray-800">All Artists</h2>
      <!-- open Dialog -->
      <button
          @click="showAddDialog = true"
          class="flex items-center gap-2 bg-indigo-600 text-white px-4 py-2 rounded-lg hover:bg-indigo-700 transition"
      >
        <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"
             stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M12 4v16m8-8H4"/>
        </svg>
        Add Artist
      </button>
    </div>
    <!-- open dialog: add new artist -->
    <v-dialog v-model="showAddDialog" max-width="500px">
      <v-card>
        <v-card-title class="text-h6">Add New Artist</v-card-title>

        <v-card-text>
          <!-- Basic Info  -->
          <div class="flex items-center gap-3">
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
                      v-on="props.on"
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
            <v-col cols="9">
              <v-select
                  v-model="newArtist.tenant_id"
                  :items="tenantOptions"
                  label="Company"
                  variant="underlined"
                  item-title="tenant_name"
                  item-value="id"
                  :filter="companyFilter"
                  :search="true"
              />
            </v-col>
            <v-col cols="3" class="d-flex">
              <v-btn color="primary"
                     @click="showAddTenantDialog = true"
                     small>
                + Add
              </v-btn>
            </v-col>
            <!-- add new tenant -->
            <v-col cols="12" v-if="showAddTenantDialog">
              <v-form ref="tenantForm" v-model="formValid">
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
                    variant="underlined"
                    :disabled="submitting"
                    :rules="[v => !v || /.+@.+\..+/.test(v) || 'E-mail must be valid']"
                ></v-text-field>

                <v-btn color="primary"
                       class="mr-3"
                       @click="submitTenant"
                       :disabled="!formValid || submitting"
                >
                  Save
                </v-btn>
                <v-btn text
                       @click="cancelTenant"
                       :disabled="submitting"
                >
                  Cancel
                </v-btn>
              </v-form>
            </v-col>
            <v-col cols="12" md="6">
              <v-select
                  label="Nation"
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

          <v-divider class="my-4"></v-divider>

          <!-- SNS Info -->
          <div class="flex items-center gap-3">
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
          </v-row>

          <v-divider class="my-4"></v-divider>

          <!-- Music Info -->
          <div class="flex items-center gap-3">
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

        <v-card-actions class="justify-end">
          <v-btn variant="text"
                 @click="showAddDialog = false">
            Cancel
          </v-btn>
          <v-btn
              color="indigo"
              class="text-white"
              @click="addArtist"
          >
            Save
          </v-btn>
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

    <!-- Filters -->
    <div class="flex flex-wrap gap-4 mb-4 items-end">
      <!-- Tenant filter -->
      <div class="w-48 flex flex-col">
        <label class="text-sm font-medium text-gray-700 mb-1">Tenant</label>
        <div class="relative">
          <select
              v-model="filters.tenant_id"
              class="h-[42px] w-full appearance-none border border-gray-300 rounded-md bg-white pl-3 pr-9 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition"
              :class="filters.tenant_id === '' ? 'text-gray-400' : 'text-gray-700'"
          >
            <option value="" disabled selected hidden>Select Tenant</option>
            <option
                v-for="tenant in tenantOptions"
                :key="tenant.id"
                :value="tenant.id"
                class="text-gray-700"
            >
              {{ tenant.tenant_name }}
            </option>
          </select>
          <span class="absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none text-gray-500">
        <i class="mdi mdi-menu-down text-xl"></i>
      </span>
        </div>
      </div>

      <!-- Search artist name -->
      <div class="w-64 flex flex-col">
        <label class="text-sm font-medium text-gray-700 mb-1">Artist Name</label>
        <div class="relative">
      <span class="absolute inset-y-0 left-0 flex items-center pl-3 pointer-events-none text-gray-500">
        <i class="mdi mdi-magnify text-lg"></i>
      </span>
          <input
              v-model="filters.english_name"
              type="text"
              class="h-[42px] w-full border border-gray-300 rounded-md bg-white pl-10 pr-3 text-sm text-gray-700 placeholder:text-gray-400 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition"
              placeholder="Search artist..."
              @keydown.enter="onFilterChange"
          />
        </div>
      </div>

      <!-- Search Korean artist name -->
      <div class="w-64 flex flex-col">
        <label class="text-sm font-medium text-gray-700 mb-1">Korean Name</label>
        <div class="relative">
      <span class="absolute inset-y-0 left-0 flex items-center pl-3 pointer-events-none text-gray-500">
        <i class="mdi mdi-magnify text-lg"></i>
      </span>
          <input
              v-model="filters.korean_name"
              type="text"
              class="h-[42px] w-full border border-gray-300 rounded-md bg-white pl-10 pr-3 text-sm text-gray-700 placeholder:text-gray-400 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition"
              placeholder="Search Korean name..."
              @keydown.enter="onFilterChange"
          />
        </div>
      </div>

      <!-- Search group members (Input + Filterable Dropdown) -->
      <div class="w-64 flex flex-col">
        <label class="text-sm font-medium text-gray-700 mb-1">
          Belonged Group
        </label>

        <div
            class="relative"
            @keydown.esc="closeGroupDropdown"
            @focusout="handleGroupFocusOut"
        >
          <div class="relative">
        <span class="absolute inset-y-0 left-0 flex items-center pl-3 pointer-events-none text-gray-500">
          <i class="mdi mdi-magnify text-lg"></i>
        </span>

            <input
                type="text"
                :value="groupDisplayValue"
                :disabled="groupLoading"
                :aria-expanded="groupDropdownOpen"
                aria-label="Filter artists by group"
                :placeholder="groupLoading ? 'Loading...' : 'All Groups'"
                class="h-[42px] w-full border border-gray-300 rounded-md bg-white pl-10 pr-14 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition"
                :class="selectedFilterGroup && !isTypingGroup ? 'text-gray-700' : 'text-gray-700 placeholder:text-gray-400'"
                @focus="openGroupDropdown"
                @click="openGroupDropdown"
                @input="onGroupInput($event.target.value)"
            />

            <!-- 清除已選 group 按鈕 -->
            <button
                v-if="filters.group_id"
                type="button"
                aria-label="Clear selected group"
                class="absolute right-8 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600 transition"
                @mousedown.prevent="selectFilterGroup('')"
            >
              <i class="mdi mdi-close-circle text-base"></i>
            </button>

            <button
                type="button"
                tabindex="-1"
                aria-label="Toggle group dropdown"
                class="absolute right-3 top-1/2 -translate-y-1/2 text-gray-500 hover:text-gray-700"
                @mousedown.prevent="toggleGroupDropdown"
            >
              <i class="mdi mdi-menu-down text-xl"></i>
            </button>
          </div>

          <div
              v-if="groupDropdownOpen"
              class="absolute z-50 mt-1 w-full max-h-60 overflow-y-auto rounded-md border border-gray-300 bg-white shadow-lg py-1"
          >
            <button
                type="button"
                class="block w-full px-3 py-2 text-left text-sm text-gray-500 hover:bg-indigo-50 focus:bg-indigo-50"
                @mousedown.prevent="selectFilterGroup('')"
            >
              All Groups
            </button>

            <button
                v-for="group in filteredGroupOptions"
                :key="group.id"
                type="button"
                class="block w-full px-3 py-2 text-left text-sm text-gray-700 hover:bg-indigo-50 focus:bg-indigo-50"
                :class="{ 'bg-indigo-50 font-medium text-indigo-700': filters.group_id === group.id }"
                @mousedown.prevent="selectFilterGroup(group.id)"
            >
              {{ group.english_name }}{{ group.korean_name ? ` (${group.korean_name})` : '' }}
            </button>

            <p
                v-if="groupQuery.trim() && !filteredGroupOptions.length"
                role="status"
                class="px-3 py-2 text-sm text-gray-500"
            >
              No matching groups
            </p>
          </div>
        </div>
      </div>

      <!-- Type filter -->
      <div class="w-32 flex flex-col">
        <label class="text-sm font-medium text-gray-700 mb-1">Type</label>
        <div class="relative">
          <select
              v-model="filters.type"
              class="h-[42px] w-full appearance-none border border-gray-300 rounded-md bg-white pl-3 pr-9 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition"
              :class="filters.type === '' ? 'text-gray-400' : 'text-gray-700'"
          >
            <option value="" disabled selected hidden>Select Type</option>
            <option value="Musician" class="text-gray-700">Musician</option>
            <option value="Actor" class="text-gray-700">Actor</option>
          </select>
          <span class="absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none text-gray-500">
        <i class="mdi mdi-menu-down text-xl"></i>
      </span>
        </div>
      </div>

      <!-- Pronouns filter -->
      <div class="w-32 flex flex-col">
        <label class="text-sm font-medium text-gray-700 mb-1">Pronouns</label>
        <div class="relative">
          <select
              v-model="filters.pronouns"
              class="h-[42px] w-full appearance-none border border-gray-300 rounded-md bg-white pl-3 pr-9 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition"
              :class="filters.pronouns === '' ? 'text-gray-400' : 'text-gray-700'"
          >
            <option value="" disabled selected hidden>C/F/M</option>
            <option value="C" class="text-gray-700">Group</option>
            <option value="F" class="text-gray-700">Female</option>
            <option value="M" class="text-gray-700">Male</option>
          </select>
          <span class="absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none text-gray-500">
        <i class="mdi mdi-menu-down text-xl"></i>
      </span>
        </div>
      </div>

      <!-- Birth year filter -->
      <div class="w-32 flex flex-col">
        <label class="text-sm font-medium text-gray-700 mb-1">Birth Year</label>
        <div class="relative">
          <select
              v-model="filters.birth_year"
              class="h-[42px] w-full appearance-none border border-gray-300 rounded-md bg-white pl-3 pr-9 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition"
              :class="filters.birth_year === '' ? 'text-gray-400' : 'text-gray-700'"
          >
            <option value="" disabled selected hidden>Select Year</option>
            <option
                v-for="year in birthYears"
                :key="year"
                :value="year"
                class="text-gray-700"
            >
              {{ year }}
            </option>
          </select>
          <span class="absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none text-gray-500">
        <i class="mdi mdi-menu-down text-xl"></i>
      </span>
        </div>
      </div>

      <!-- Reset button -->
      <button
          type="button"
          class="h-[42px] px-4 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-indigo-500 transition"
          @click="resetFilters"
      >
        Reset
      </button>

      <!-- Submit button -->
      <button
          type="button"
          class="h-[42px] px-4 text-sm font-medium rounded-md bg-gray-800 text-white hover:bg-gray-900 focus:outline-none focus:ring-2 focus:ring-indigo-500 transition"
          @click="onFilterChange"
      >
        Submit
      </button>
    </div>

    <!-- Table -->
    <div class="overflow-x-auto bg-white rounded-lg shadow">
      <table class="min-w-full text-sm text-gray-700">
        <thead class="bg-gray-100 text-left text-gray-600 uppercase text-xs">
        <tr>
          <th class="w-32 px-4 py-2 text-left">Artist Id</th>
          <th class="w-32 px-4 py-2 text-left">Image</th>
          <th class="w-32 px-4 py-2 text-left">EN Name</th>
          <th class="w-32 px-4 py-2 text-left">KR Name</th>
          <th class="w-32 px-4 py-2 text-left">Debut Year</th>
          <th class="w-32 px-4 py-2 text-left">Birth</th>
          <th class="w-32 px-4 py-2 text-left">Belong Tenant</th>
          <th class="w-32 px-4 py-2 text-left">Pronouns</th>
          <th class="w-32 px-4 py-2 text-left">Type</th>
          <th class="w-32 px-4 py-2 text-left">Status</th>
          <th class="w-32 px-4 py-2 text-left">Actions</th>
        </tr>
        </thead>
        <tbody>
        <tr v-for="a in artists"
            :key="a.artist_id"
            class="border-t hover:bg-gray-50 transition">
          <td class="px-4 py-2 font-mono">{{ a.artist_id || '-' }}</td>
          <td class="px-4 py-2">
            <img
                v-if="a.image"
                :src="a.image"
                alt="artist"
                class="h-10 w-10 rounded object-cover"
            />
            <span v-else>-</span>
          </td>
          <td class="px-4 py-2">{{ a.artist_en_name || '-' }}</td>
          <td class="px-4 py-2">{{ a.artist_kr_name || '-' }}</td>
          <td class="px-4 py-2">{{ a.debut || '-' }}</td>
          <td class="px-4 py-2">{{ formatDate(a.birth) || '-' }}</td>
          <td class="px-4 py-2">{{ a.belong_tenant || '-' }}</td>
          <td class="px-4 py-2">{{ a.pronouns || '-' }}</td>
          <td class="px-4 py-2 capitalize">
            <div v-if="a.type && a.type.length" class="flex flex-wrap gap-1">
              <span
                  v-for="t in a.type"
                  :key="t"
                  class="px-2 py-1 rounded text-xs font-medium"
                  :class="typeClass(t)"
              >
                {{ t }}
              </span>
            </div>
            <span v-else>-</span>
          </td>
          <td class="px-4 py-2">{{ a.is_active === null ? '-' : (a.is_active ? 'Active' : 'Inactive') }}</td>
          <td class="px-4 py-2 flex gap-2">
            <button
                @click.stop="viewArtistDetail(a.id)"
                class="px-2 py-1 rounded text-xs font-medium cursor-pointer border border-green-600 text-green-600 hover:bg-green-50 transition"
            >
              Update
            </button>
            <button
                v-if="a.is_active !== null"
                @click.stop="openChangeStatusDialog(a)"
                class="px-2 py-1 rounded text-xs font-medium cursor-pointer border border-red-600 text-red-600 hover:bg-red-50 transition"
                :class="a.is_active
                  ? 'border border-red-600 text-red-600 hover:bg-red-50'
                  : 'border border-blue-600 text-blue-600 hover:bg-blue-50'"
            >
              {{ a.is_active ? 'Inactive' : 'Active' }}
            </button>
          </td>
        </tr>
        <tr v-if="!loading && artists.length === 0">
          <td colspan="6" class="text-center text-gray-500 py-6">No artists found</td>
        </tr>
        </tbody>
      </table>
    </div>

    <!-- Confirm change artist's status dialog -->
    <v-dialog v-model="deleteDialog" persistent max-width="400">
      <v-card>
        <v-card-title class="text-h6">Status Changing Confirmation</v-card-title>
        <v-card-text>
          Are you sure you want to
          <b>{{ selectedArtistStatus === 'active' ? 'Activate' : 'Inactivate' }}</b> <b>{{ selectedArtistName }}</b>?
        </v-card-text>
        <v-card-actions class="justify-end">
          <v-btn @click="deleteDialog = false">Cancel</v-btn>
          <v-btn
              :color="selectedArtistStatus === 'active' ? 'red' : 'blue'"
              @click="confirmChangeStatus"
          >
            Confirm
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <!-- Artist Details Dialog -->
    <v-dialog v-model="showDialog" max-width="800px">
      <v-card>
        <v-card-title class="text-h6 flex justify-between items-center">
          Artist Details
        </v-card-title>

        <v-card-text>
          <v-skeleton-loader v-if="dialogLoading" type="card"/>

          <div v-else class="space-y-8">
            <!-- Basic Info Section -->
            <div>
              <div class="flex justify-between items-center mb-2">
                <!-- Title -->
                <div class="flex items-center gap-3">
                  <h3 class="text-lg font-semibold">Basic Info</h3>
                  <StatusChip :edit="editSection.basic"/>
                </div>
                <!-- StatusChip & edit icon -->
                <div class="flex gap-2">
                  <v-btn
                      icon
                      variant="text"
                      @click="startEdit('basic')"
                      v-if="!editSection.basic"
                  >
                    <v-icon>mdi-pencil</v-icon>
                  </v-btn>

                  <div v-if="editSection.basic" class="flex gap-2">
                    <v-btn size="small" color="success" @click="saveSection('basic')">Save</v-btn>
                    <v-btn size="small" color="error" @click="cancelSection('basic')">Cancel</v-btn>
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
                        :readonly="!editSection.basic"
                    />
                  </v-col>
                  <v-col cols="12" md="6">
                    <template v-if="!editSection.basic">
                      <!-- View Mode -->
                      <v-text-field
                          v-model="selectedArtist.tenant_name"
                          label="Company"
                          variant="underlined"
                          :readonly="!editSection.basic"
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
                        :readonly="!editSection.basic"
                    />
                  </v-col>
                  <v-col cols="12" md="6">
                    <v-text-field
                        v-model="selectedArtist.artist_kr_name"
                        label="Korean Name"
                        variant="underlined"
                        :readonly="!editSection.basic"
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
                        :readonly="!editSection.basic"
                    />
                  </v-col>
                  <v-col cols="12" md="3">
                    <v-select
                        v-model="selectedArtist.type"
                        :items="typeOptions"
                        label="Type"
                        multiple
                        variant="underlined"
                        :readonly="!editSection.basic"
                    />
                  </v-col>
                  <v-col cols="12" md="3">
                    <v-select
                        v-model="selectedArtist.nation"
                        :items="nationOptions"
                        label="Nation"
                        variant="underlined"
                        :readonly="!editSection.basic"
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
                            :readonly="!editSection.basic"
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
                            :readonly="!editSection.basic"
                            variant="underlined"
                            v-bind="editSection.basic ? props : {}"
                            v-on="editSection.basic ? props.on : {}"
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
                        :readonly="!editSection.basic"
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
                      <div class="d-flex align-center gap-2">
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
            </div>

            <!-- SNS Section -->
            <div>
              <div class="flex justify-between items-center mb-2">
                <!-- Title -->
                <div class="flex items-center gap-3">
                  <h3 class="text-lg font-semibold">SNS Info</h3>
                  <StatusChip :edit="editSection.sns"/>
                </div>
                <!-- StatusChip & edit icon -->
                <div class="flex gap-2">
                  <v-btn
                      icon
                      variant="text"
                      @click="startEdit('sns')"
                      v-if="!editSection.sns"
                  >
                    <v-icon>mdi-pencil</v-icon>
                  </v-btn>

                  <div v-if="editSection.sns" class="flex gap-2">
                    <v-btn size="small" color="success" @click="saveSection('sns')">Save</v-btn>
                    <v-btn size="small" color="error" @click="cancelSection('sns')">Cancel</v-btn>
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
                        :readonly="!editSection.sns"
                    />
                  </v-col>
                  <v-col cols="12" md="6">
                    <v-text-field
                        v-model="selectedArtist.instagram_user"
                        label="Instagram User Name"
                        variant="underlined"
                        :readonly="!editSection.sns"
                    />
                  </v-col>
                  <v-col cols="12" md="6">
                    <v-select
                        v-model="selectedArtist.threads"
                        :items="threadsOption"
                        label="Threads"
                        variant="underlined"
                        :readonly="!editSection.sns"
                    />
                  </v-col>
                  <v-col cols="12" md="6">
                    <v-text-field
                        v-model="selectedArtist.tiktok_id"
                        label="Tiktok ID"
                        variant="underlined"
                        :readonly="!editSection.sns"
                    />
                  </v-col>
                  <v-col cols="12" md="6">
                    <v-text-field
                        v-model="selectedArtist.bilibili_id"
                        label="Bilibili ID"
                        variant="underlined"
                        :readonly="!editSection.sns"
                    />
                  </v-col>
                  <v-col cols="12" md="6">
                    <v-text-field
                        v-model="selectedArtist.weibo_id"
                        label="Weibo ID"
                        variant="underlined"
                        :readonly="!editSection.sns"
                    />
                  </v-col>
                </v-row>
              </div>
            </div>

            <!-- Music Section -->
            <div>
              <div class="flex justify-between items-center mb-2">
                <!-- Title -->
                <div class="flex items-center gap-3">
                  <h3 class="text-lg font-semibold">Music Info</h3>
                  <StatusChip :edit="editSection.music"/>
                </div>
                <!-- StatusChip & edit icon -->
                <div class="flex gap-2">
                  <v-btn
                      icon
                      variant="text"
                      @click="startEdit('music')"
                      v-if="!editSection.music"
                  >
                    <v-icon>mdi-pencil</v-icon>
                  </v-btn>

                  <div v-if="editSection.music" class="flex gap-2">
                    <v-btn size="small" color="success" @click="saveSection('music')">Save</v-btn>
                    <v-btn size="small" color="error" @click="cancelSection('music')">Cancel</v-btn>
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
                        :readonly="!editSection.music"
                    />
                  </v-col>
                  <v-col cols="12" md="6">
                    <v-text-field
                        v-model="selectedArtist.spotify_id"
                        label="Spotify ID"
                        variant="underlined"
                        :readonly="!editSection.music"
                    />
                  </v-col>
                   <v-col cols="12" md="6">
                    <v-text-field
                        v-model="selectedArtist.apple_id"
                        label="Apple ID"
                        variant="underlined"
                        :readonly="!editSection.music"
                    />
                  </v-col>
                  <v-col cols="12" md="6">
                    <v-text-field
                        v-model="selectedArtist.melon_id"
                        label="Melon ID"
                        variant="underlined"
                        :readonly="!editSection.music"
                    />
                  </v-col>
                  <v-col cols="12" md="6">
                    <v-text-field
                        v-model="selectedArtist.genie_id"
                        label="Genie ID"
                        variant="underlined"
                        :readonly="!editSection.music"
                    />
                  </v-col>
                </v-row>
              </div>
            </div>
          </div>

        </v-card-text>
      </v-card>
    </v-dialog>

    <!-- Pagination -->
    <div class="flex justify-between items-center mt-4 flex-wrap gap-2">
      <!-- per page limit -->
      <div class="flex items-center gap-2">
        <span class="text-sm text-gray-600">Rows per page:</span>
        <select v-model="limit" class="border border-gray-300 rounded px-2 py-1">
          <option v-for="n in [5, 10, 20, 50]" :key="n" :value="n">{{ n }}</option>
        </select>
      </div>

      <!-- pagination -->
      <div class="flex items-center gap-2">
        <button @click="page = 1" :disabled="page === 1"
                class="px-3 py-1 rounded border hover:bg-gray-100 disabled:opacity-50">« First
        </button>
        <button @click="page = page - 1" :disabled="page === 1"
                class="px-3 py-1 rounded border hover:bg-gray-100 disabled:opacity-50">‹ Prev
        </button>

        <span class="text-sm text-gray-600">Page {{ page }} of {{ totalPages }}</span>

        <button @click="page = page + 1" :disabled="page === totalPages"
                class="px-3 py-1 rounded border hover:bg-gray-100 disabled:opacity-50">Next ›
        </button>
        <button @click="page = totalPages" :disabled="page === totalPages"
                class="px-3 py-1 rounded border hover:bg-gray-100 disabled:opacity-50">Last »
        </button>
      </div>
      <!-- Loading -->
      <div v-if="loading" class="text-center py-6 text-gray-500">Loading...</div>
    </div>

  </div>
</template>

<style scoped>

</style>
