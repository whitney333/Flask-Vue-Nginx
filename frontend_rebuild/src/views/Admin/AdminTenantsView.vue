<script setup>
import {ref, onMounted, watch, computed} from "vue";
import {countries} from "country-flag-icons";
import axios from "@/axios";
import StatusChip from "@/components/StatusChip.vue"

// dropdown list options
const statusOptions = [
  { title: "Active", value: "active" },
  { title: "Suspended", value: "suspended" },
  { title: "Closed", value: "closed" },
];
const statusColors = { active: "green-darken-2", suspended: "orange-darken-4", closed: "grey-darken-2" };
const statusLabel = (status) => statusOptions.find((option) => option.value === status)?.title || status || "Unknown";

// located_country is stored as a two-letter ISO 3166-1 code
const regionNames = new Intl.DisplayNames(["en"], { type: "region" });
const countryLabels = { HK: "Hong Kong", MO: "Macao" };
const nonCountryCodes = ["AC", "EU", "IC", "TA"];
const countryName = (code) => (code ? countryLabels[code] || regionNames.of(code) : "");
const countryOptions = countries
  .filter((code) => /^[A-Z]{2}$/.test(code) && !nonCountryCodes.includes(code))
  .map((code) => ({ title: countryName(code), value: code }))
  .sort((a, b) => a.title.localeCompare(b.title, "en"));

const tenantName = (tenant) => tenant.tenant_name || "Unnamed tenant";
const tenantInitial = (tenant) => (Array.from(tenantName(tenant).trim())[0] || "—").toUpperCase();

const tenants = ref([]);
const loading = ref(true);
const loaded = ref(false); // keeps the current rows on screen while the list refreshes
const listError = ref(false);
let listRequestId = 0;
// pagination
const page = ref(1); // current page
const limit = ref(10); // per page limit
const total = ref(0); // total tenants
const totalPages = computed(() => Math.max(1, Math.ceil(total.value / limit.value)));
const firstResult = computed(() => (page.value - 1) * limit.value + 1);
const lastResult = computed(() => Math.min(page.value * limit.value, total.value));
const paginationOptions = [5, 10, 20, 50];
const changePageSize = (size) => {
  page.value = 1;
  limit.value = size;
};

// sorting
const columns = [
  { label: "Tenant", sort: "tenant_name" },
  { label: "Country", sort: "located_country" },
  { label: "Parent company" },
  { label: "Contact" },
  { label: "Status", sort: "status" },
  { label: "Created", sort: "created_at", firstOrder: "desc" },
  { label: "Updated", sort: "updated_at", firstOrder: "desc" },
];
const sortOptions = [{ label: "Tenant number", sort: "tenant_id" }, ...columns.filter((column) => column.sort)];
const sorting = ref({ field: "tenant_id", order: "asc" });
const setSorting = (field, order) => {
  page.value = 1;
  sorting.value = { field, order };
};
const flipOrder = () => (sorting.value.order === "asc" ? "desc" : "asc");
const sortBy = ({ sort, firstOrder = "asc" }) => setSorting(sort, sorting.value.field === sort ? flipOrder() : firstOrder);
const sortByField = (field) => setSorting(field, sortOptions.find((option) => option.sort === field).firstOrder ?? "asc");
const ariaSort = ({ sort }) => {
  if (!sort) return undefined;
  if (sorting.value.field !== sort) return "none";
  return sorting.value.order === "asc" ? "ascending" : "descending";
};
const sortIcon = ({ sort }) => {
  if (sorting.value.field !== sort) return "mdi-unfold-more-horizontal";
  return sorting.value.order === "asc" ? "mdi-arrow-up" : "mdi-arrow-down";
};

// Only http(s) addresses become links; anything else is shown as plain text.
const websiteLink = (website) => {
  if (!website) return null;
  try {
    const url = new URL(/^[a-z][a-z\d+.-]*:/i.test(website) ? website : `https://${website}`);
    return ["http:", "https:"].includes(url.protocol) ? url.href : null;
  } catch {
    return null;
  }
};
const websiteLabel = (website) => website.replace(/^https?:\/\/(www\.)?/i, "").replace(/\/$/, "");

// parent company: stored as the id of another tenant
const tenantOptions = ref([]);
const savedParent = ref(null);
// A tenant cannot be its own parent. The list only has active tenants, so keep the saved parent selectable.
const parentOptions = computed(() => {
  const parent = savedParent.value;
  const options = tenantOptions.value.filter((tenant) => tenant.id !== selectedTenant.value.tenant_id && tenant.id !== parent?.id);
  return parent ? [parent, ...options] : options;
});

// edit tenant
const showDialog = ref(false);
const selectedTenant = ref({});
const detailLoading = ref(false);
const detailError = ref(false);
let detailRequestId = 0;
const editMode = ref(false);
const savingTenant = ref(false);
const detailForm = ref(null);
let tenantDraft = {};

// close tenant
const closeTenantDialog = ref(false);
const tenantToClose = ref({});
const closingTenant = ref(false);

// add new tenant
const showAddDialog = ref(false);
const addingTenant = ref(false);
const addForm = ref(null);
const emptyTenant = () => ({
  tenant_name: "",
  website: "",
  email: "",
  located_country: null,
  parent_company: null
});
const newTenant = ref(emptyTenant());

const nameRules = [(v) => !!v?.trim() || "Tenant name is required"];
const emailRules = [(v) => !v || /.+@.+\..+/.test(v) || "E-mail must be valid"];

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

// preprocess empty value to null
const normalizeValue = (value) => value?.trim() || null;

const tenantPayload = (tenant) => ({
  tenant_name: tenant.tenant_name.trim(),
  website: normalizeValue(tenant.website),
  email: normalizeValue(tenant.email),
  located_country: tenant.located_country || null,
  parent_company: tenant.parent_company || null
});

// filters
const emptyFilters = () => ({ name: "", status: null });
const filters = ref(emptyFilters());
const appliedFilters = ref(emptyFilters());
const hasFilters = computed(() => Object.values(appliedFilters.value).some(Boolean));
const canReset = computed(() => hasFilters.value || Object.values(filters.value).some(Boolean));

const onFilterChange = () => {
  page.value = 1;
  appliedFilters.value = { ...filters.value, name: filters.value.name.trim() };
};

const resetFilters = () => {
  filters.value = emptyFilters();
  onFilterChange();
};

// fetch all tenants
const fetchTenants = async () => {
  const requestId = ++listRequestId;
  loading.value = true;
  listError.value = false;
  try {
    const res = await axios.get("/admin/v1/tenants", {
      params: {
        page: page.value,
        limit: limit.value,
        tenant_name: appliedFilters.value.name,
        status: appliedFilters.value.status ?? "",
        sort: sorting.value.field,
        order: sorting.value.order
      }
    });
    if (requestId === listRequestId) {
      loaded.value = true;
      tenants.value = res.data.data ?? [];
      total.value = res.data.total ?? 0;
      // the last page can disappear when its rows no longer match
      if (page.value > totalPages.value) page.value = totalPages.value;
    }
  } catch (err) {
    if (requestId === listRequestId) listError.value = true;
    console.error("Error fetching tenants:", err);
  } finally {
    if (requestId === listRequestId) loading.value = false;
  }
};

// get parent company options
const getTenantDropDownList = async () => {
  try {
    const res = await axios.get("/admin/v1/tenants/list");
    tenantOptions.value = res.data.data ?? [];
  } catch (err) {
    console.error("Error fetching tenant list:", err);
  }
};

const refreshTenants = () => Promise.all([fetchTenants(), getTenantDropDownList()]);

// view specific tenant
const viewTenantDetail = async (tenantId, { edit = false } = {}) => {
  const requestId = ++detailRequestId;
  detailLoading.value = true;
  detailError.value = false;
  editMode.value = false;
  selectedTenant.value = {};
  savedParent.value = null;
  showDialog.value = true;

  try {
    const res = await axios.get(`/admin/v1/tenants/${tenantId}`);
    if (requestId === detailRequestId) {
      selectedTenant.value = res.data.data || {};
      detailError.value = !selectedTenant.value.tenant_id;
      const { parent_company, parent_company_name } = selectedTenant.value;
      if (parent_company) savedParent.value = { id: parent_company, tenant_name: parent_company_name || parent_company };
      if (edit && !detailError.value) startEdit();
    }
  } catch (err) {
    if (requestId === detailRequestId) detailError.value = true;
    console.error("Fetch tenant details failed:", err);
  } finally {
    if (requestId === detailRequestId) detailLoading.value = false;
  }
};

const startEdit = () => {
  tenantDraft = { ...selectedTenant.value };
  editMode.value = true;
};

const cancelEdit = () => {
  selectedTenant.value = tenantDraft;
  editMode.value = false;
  detailForm.value?.resetValidation();
};

// update tenant
const updateTenant = async () => {
  if (!editMode.value || savingTenant.value) return;
  savingTenant.value = true;
  try {
    const { valid } = await detailForm.value.validate();
    if (!valid) return;
    await axios.put(`/admin/v1/tenants/${selectedTenant.value.tenant_id}/update`, {
      ...tenantPayload(selectedTenant.value),
      status: selectedTenant.value.status
    });
    editMode.value = false;
    showMessage("Tenant updated.", "success");
    refreshTenants();
  } catch (err) {
    showMessage(err.response?.data?.error || "Could not update the tenant. Please try again.", "error");
  } finally {
    savingTenant.value = false;
  }
};

// add new tenant
const addTenant = async () => {
  if (addingTenant.value) return;
  addingTenant.value = true;
  try {
    const { valid } = await addForm.value.validate();
    if (!valid) return;
    await axios.post("/admin/v1/tenants", tenantPayload(newTenant.value));
    showAddDialog.value = false;
    newTenant.value = emptyTenant();
    showMessage("Tenant added successfully.", "success");
    refreshTenants();
  } catch (err) {
    if (err.response?.status === 409) {
      showMessage("Tenant already exists. Please check tenant name, email and website.", "error");
    } else if (err.response?.status === 400) {
      showMessage(err.response.data?.error || "Please check again.", "warning");
    } else {
      showMessage("Server error. Please try again later.", "error");
    }
  } finally {
    addingTenant.value = false;
  }
};

// open close tenant dialog
const openCloseTenantDialog = (tenant) => {
  tenantToClose.value = tenant;
  closeTenantDialog.value = true;
};

// confirm close tenant
const confirmCloseTenant = async () => {
  if (closingTenant.value) return;
  closingTenant.value = true;
  try {
    await axios.patch(`/admin/v1/tenants/${tenantToClose.value.tenant_id}/cancel`, {});
    closeTenantDialog.value = false;
    refreshTenants();
  } catch (err) {
    console.error("Close tenant failed:", err);
    showMessage("Could not close the tenant. Please try again.", "error");
  } finally {
    closingTenant.value = false;
  }
};

const formatDate = (date) => {
  if (!date) return "—";
  const d = new Date(date);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};

onMounted(refreshTenants);

watch([page, limit, appliedFilters, sorting], fetchTenants);
</script>

<template>
  <section class="tenant-page" aria-labelledby="tenants-title">
    <div class="tenant-shell">
      <header class="tenant-heading">
        <div class="tenant-heading-title">
          <div class="tenant-heading-icon" aria-hidden="true"><v-icon icon="mdi-domain" /></div>
          <div>
            <h1 id="tenants-title">Tenants</h1>
            <p v-if="loaded && !listError" aria-live="polite">{{ total.toLocaleString() }} {{ hasFilters ? "matching" : "registered" }} {{ total === 1 ? "tenant" : "tenants" }}</p>
          </div>
        </div>
        <v-btn color="indigo-darken-2" variant="flat" prepend-icon="mdi-plus" class="text-none tenant-add-button" @click="showAddDialog = true">
          Add tenant
        </v-btn>
      </header>

      <div class="tenant-directory">
        <!-- Outlines use ring-* because Vuetify's .border utility is !important and overrides Tailwind border colors -->
        <form
          class="grid grid-cols-1 items-end gap-3 p-4 shadow-[inset_0_-1px_0_#e5e7eb] sm:grid-cols-2 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)_auto] lg:p-5"
          aria-label="Filter tenants"
          @submit.prevent="onFilterChange"
        >
          <div class="flex min-w-0 flex-col">
            <label for="tenant-filter-name" class="mb-1 text-sm font-medium text-gray-700">Tenant name</label>
            <div class="relative">
              <span class="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3 text-gray-500" aria-hidden="true">
                <i class="mdi mdi-magnify text-lg"></i>
              </span>
              <input
                id="tenant-filter-name"
                v-model="filters.name"
                type="text"
                placeholder="Search tenant name..."
                class="h-11 w-full rounded-lg pl-10 pr-10 text-sm text-gray-700 ring-1 ring-inset ring-gray-300 transition placeholder:text-gray-500 focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
              <button
                v-if="filters.name"
                type="button"
                aria-label="Clear tenant name"
                class="absolute inset-y-0 right-2 px-1 text-gray-500 hover:text-gray-700"
                @click="filters.name = ''"
              >
                <i class="mdi mdi-close-circle" aria-hidden="true"></i>
              </button>
            </div>
          </div>
          <div class="flex min-w-0 flex-col">
            <label for="tenant-filter-status" class="mb-1 text-sm font-medium text-gray-700">Status</label>
            <div class="relative">
              <select
                id="tenant-filter-status"
                v-model="filters.status"
                class="h-11 w-full appearance-none rounded-lg pl-3 pr-9 text-sm ring-1 ring-inset ring-gray-300 transition focus:outline-none focus:ring-2 focus:ring-indigo-500"
                :class="filters.status === null ? 'text-gray-500' : 'text-gray-700'"
              >
                <option :value="null">All statuses</option>
                <option v-for="option in statusOptions" :key="option.value" :value="option.value" class="text-gray-700">{{ option.title }}</option>
              </select>
              <span class="pointer-events-none absolute inset-y-0 right-3 flex items-center text-gray-500" aria-hidden="true">
                <i class="mdi mdi-menu-down text-xl"></i>
              </span>
            </div>
          </div>
          <div class="flex flex-wrap items-center gap-2 sm:col-span-2 lg:col-span-1">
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
        </form>

        <div v-if="loading && !loaded" class="tenant-list-state" role="status" aria-label="Loading tenants">
          <v-skeleton-loader type="list-item-avatar-two-line@4" aria-hidden="true" />
        </div>
        <div v-else-if="listError" class="tenant-list-state">
          <v-alert type="error" variant="tonal">Could not load the tenant list.</v-alert>
          <v-btn color="indigo-darken-2" variant="tonal" class="text-none" @click="fetchTenants">Retry</v-btn>
        </div>
        <div v-else-if="!tenants.length" class="tenant-list-state tenant-empty-state" role="status">
          <v-icon icon="mdi-domain" size="28" aria-hidden="true" />
          <p>{{ hasFilters ? "No tenants match these filters." : "No tenants yet." }}</p>
          <v-btn v-if="hasFilters" color="indigo-darken-2" variant="tonal" class="text-none" @click="resetFilters">Clear filters</v-btn>
          <v-btn v-else color="indigo-darken-2" variant="tonal" class="text-none" @click="showAddDialog = true">Add tenant</v-btn>
        </div>
        <template v-else>
          <div class="tenant-mobile-sort">
            <label for="tenant-sort">Sort by</label>
            <select id="tenant-sort" :value="sorting.field" @change="sortByField($event.target.value)">
              <option v-for="option in sortOptions" :key="option.sort" :value="option.sort">{{ option.label }}</option>
            </select>
            <v-btn
                :icon="sorting.order === 'asc' ? 'mdi-arrow-up' : 'mdi-arrow-down'"
                variant="text"
                size="small"
                :aria-label="sorting.order === 'asc' ? 'Ascending, switch to descending' : 'Descending, switch to ascending'"
                @click="setSorting(sorting.field, flipOrder())"
            />
          </div>
          <table class="tenant-table" :class="{ 'tenant-table-refreshing': loading }" role="table" aria-label="Tenant list" :aria-busy="loading">
            <thead role="rowgroup">
              <tr role="row">
                <th v-for="column in columns" :key="column.label" scope="col" role="columnheader" :aria-sort="ariaSort(column)">
                  <button
                      v-if="column.sort"
                      type="button"
                      class="tenant-sort-button"
                      :class="{ 'tenant-sort-active': sorting.field === column.sort }"
                      @click="sortBy(column)"
                  >
                    {{ column.label }}
                    <i class="mdi" :class="sortIcon(column)" aria-hidden="true"></i>
                  </button>
                  <template v-else>{{ column.label }}</template>
                </th>
                <th scope="col" role="columnheader" class="tenant-actions-heading">Actions</th>
              </tr>
            </thead>
            <tbody role="rowgroup">
              <tr v-for="tenant in tenants" :key="tenant.tenant_id" role="row">
                <th scope="row" role="rowheader" class="tenant-identity-cell">
                  <div class="tenant-identity">
                    <v-avatar rounded="lg" size="44" class="tenant-avatar">{{ tenantInitial(tenant) }}</v-avatar>
                    <div class="tenant-name">
                      <button type="button" class="tenant-link" @click="viewTenantDetail(tenant.tenant_id)"><strong>{{ tenantName(tenant) }}</strong></button>
                      <small v-if="tenant.tenant_number" class="tenant-number">#{{ tenant.tenant_number }}</small>
                    </div>
                  </div>
                </th>
                <td role="cell">
                  <span class="tenant-mobile-label">Country</span>
                  <span v-if="tenant.located_country" class="tenant-country">
                    <span class="fi" :class="`fi-${tenant.located_country.toLowerCase()}`" aria-hidden="true"></span>
                    {{ countryName(tenant.located_country) }}
                  </span>
                  <span v-else>—</span>
                </td>
                <td role="cell">
                  <span class="tenant-mobile-label">Parent company</span>
                  <button v-if="tenant.parent_company" type="button" class="tenant-link" @click="viewTenantDetail(tenant.parent_company)">{{ tenant.parent_company_name || tenant.parent_company }}</button>
                  <span v-else>—</span>
                </td>
                <td role="cell">
                  <span class="tenant-mobile-label">Contact</span>
                  <div v-if="tenant.website || tenant.email" class="tenant-dates">
                    <a v-if="websiteLink(tenant.website)" :href="websiteLink(tenant.website)" target="_blank" rel="noopener noreferrer" class="tenant-link">{{ websiteLabel(tenant.website) }}</a>
                    <span v-else-if="tenant.website">{{ tenant.website }}</span>
                    <small v-if="tenant.email"><a :href="`mailto:${tenant.email}`" class="tenant-link">{{ tenant.email }}</a></small>
                  </div>
                  <span v-else>—</span>
                </td>
                <td role="cell">
                  <span class="tenant-mobile-label">Status</span>
                  <div class="tenant-dates">
                    <div>
                      <v-chip size="small" variant="tonal" :color="statusColors[tenant.status] || 'grey-darken-2'">
                        {{ statusLabel(tenant.status) }}
                      </v-chip>
                    </div>
                    <small v-if="tenant.closed_at" class="tenant-date">{{ formatDate(tenant.closed_at) }}</small>
                  </div>
                </td>
                <td role="cell">
                  <span class="tenant-mobile-label">Created</span>
                  <span class="tenant-date">{{ formatDate(tenant.created_at) }}</span>
                </td>
                <td role="cell">
                  <span class="tenant-mobile-label">Updated</span>
                  <span class="tenant-date">{{ formatDate(tenant.updated_at) }}</span>
                </td>
                <td role="cell" class="tenant-actions-cell">
                  <div class="tenant-row-actions">
                    <v-btn size="small" color="indigo-darken-2" variant="text" class="text-none" :aria-label="`View ${tenantName(tenant)}`" @click="viewTenantDetail(tenant.tenant_id)">View details</v-btn>
                    <v-menu location="bottom end">
                      <template #activator="{ props }">
                        <v-btn v-bind="props" icon="mdi-dots-horizontal" size="small" variant="text" :aria-label="`Actions for ${tenantName(tenant)}`" />
                      </template>
                      <v-list density="compact" min-width="162">
                        <v-list-item title="Edit" prepend-icon="mdi-pencil-outline" @click="viewTenantDetail(tenant.tenant_id, { edit: true })" />
                        <v-list-item v-if="tenant.status !== 'closed'" title="Close tenant" base-color="error" prepend-icon="mdi-close-circle-outline" @click="openCloseTenantDialog(tenant)" />
                      </v-list>
                    </v-menu>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </template>

        <footer v-if="loaded && !listError && tenants.length" class="tenant-pagination">
          <label class="tenant-page-size">
            <span>Rows per page</span>
            <select :value="limit" @change="changePageSize(Number($event.target.value))">
              <option v-for="size in paginationOptions" :key="size" :value="size">{{ size }}</option>
            </select>
          </label>
          <span class="tenant-page-range">{{ firstResult }}–{{ lastResult }} of {{ total }}</span>
          <nav class="tenant-pager" aria-label="Tenant pages">
            <v-btn icon="mdi-page-first" variant="text" size="small" aria-label="First page" :disabled="page <= 1" @click="page = 1" />
            <v-btn icon="mdi-chevron-left" variant="text" size="small" aria-label="Previous page" :disabled="page <= 1" @click="page--" />
            <span class="tenant-page-number" :aria-label="`Page ${page} of ${totalPages}`">{{ page }} / {{ totalPages }}</span>
            <v-btn icon="mdi-chevron-right" variant="text" size="small" aria-label="Next page" :disabled="page >= totalPages" @click="page++" />
            <v-btn icon="mdi-page-last" variant="text" size="small" aria-label="Last page" :disabled="page >= totalPages" @click="page = totalPages" />
          </nav>
        </footer>
      </div>
    </div>

    <!-- open dialog: add new tenant -->
    <v-dialog v-model="showAddDialog" max-width="760" scrollable :persistent="addingTenant" aria-labelledby="add-tenant-title">
      <v-card class="tenant-dialog">
        <header class="tenant-dialog-header">
          <h2 id="add-tenant-title">Add tenant</h2>
          <v-btn icon="mdi-close" variant="text" aria-label="Close add tenant dialog" :disabled="addingTenant" @click="showAddDialog = false" />
        </header>

        <v-card-text class="tenant-dialog-body">
          <v-form id="add-tenant-form" ref="addForm" :disabled="addingTenant" @submit.prevent="addTenant">
            <v-row dense>
              <v-col cols="12">
                <v-text-field v-model="newTenant.tenant_name" label="Tenant Name (required)" :rules="nameRules" variant="underlined" />
              </v-col>
              <v-col cols="12" md="6">
                <v-autocomplete v-model="newTenant.located_country" :items="countryOptions" label="Located Country" variant="underlined" clearable />
              </v-col>
              <v-col cols="12" md="6">
                <v-autocomplete
                    v-model="newTenant.parent_company"
                    :items="tenantOptions"
                    item-title="tenant_name"
                    item-value="id"
                    label="Parent Company"
                    variant="underlined"
                    clearable
                />
              </v-col>
              <v-col cols="12" md="6">
                <v-text-field v-model="newTenant.website" label="Website" variant="underlined" />
              </v-col>
              <v-col cols="12" md="6">
                <v-text-field v-model="newTenant.email" label="Email" :rules="emailRules" variant="underlined" />
              </v-col>
            </v-row>
          </v-form>
        </v-card-text>

        <v-card-actions class="tenant-dialog-actions">
          <v-btn variant="text" class="text-none" :disabled="addingTenant" @click="showAddDialog = false">Cancel</v-btn>
          <v-btn type="submit" form="add-tenant-form" color="indigo-darken-2" variant="flat" class="text-none" :loading="addingTenant" :disabled="addingTenant">Add tenant</v-btn>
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

    <!-- Confirm close tenant dialog -->
    <v-dialog v-model="closeTenantDialog" persistent max-width="420" aria-labelledby="tenant-close-title">
      <v-card class="tenant-dialog">
        <header class="tenant-dialog-header">
          <h2 id="tenant-close-title">Close tenant?</h2>
        </header>
        <v-card-text>
          <strong>{{ tenantName(tenantToClose) }}</strong> will be marked as closed.
        </v-card-text>
        <v-card-actions class="tenant-dialog-actions">
          <v-btn variant="text" class="text-none" :disabled="closingTenant" @click="closeTenantDialog = false">Cancel</v-btn>
          <v-btn color="error" variant="flat" class="text-none" :loading="closingTenant" @click="confirmCloseTenant">Close tenant</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <!-- Tenant details dialog -->
    <v-dialog v-model="showDialog" max-width="840" scrollable :persistent="savingTenant" aria-labelledby="tenant-detail-title">
      <v-card class="tenant-dialog">
        <header class="tenant-dialog-header">
          <div class="tenant-detail-title">
            <v-avatar v-if="selectedTenant.tenant_id" rounded="lg" size="48" class="tenant-avatar">{{ tenantInitial(selectedTenant) }}</v-avatar>
            <div>
              <h2 id="tenant-detail-title">{{ selectedTenant.tenant_id ? tenantName(selectedTenant) : "Tenant details" }}</h2>
              <p v-if="selectedTenant.tenant_number">#{{ selectedTenant.tenant_number }}</p>
            </div>
          </div>
          <v-btn icon="mdi-close" variant="text" aria-label="Close tenant details" :disabled="savingTenant" @click="showDialog = false" />
        </header>

        <v-card-text class="tenant-dialog-body">
          <v-skeleton-loader v-if="detailLoading" type="heading, paragraph, paragraph" role="status" aria-label="Loading tenant details" />
          <v-alert v-else-if="detailError" type="error" variant="tonal">Could not load the tenant details.</v-alert>

          <v-form v-else ref="detailForm" :readonly="!editMode || savingTenant" @submit.prevent="updateTenant">
            <div class="tenant-section-heading">
              <div class="tenant-section-title">
                <h3>Basic info</h3>
                <StatusChip :edit="editMode"/>
              </div>
              <v-btn v-if="!editMode" key="edit" prepend-icon="mdi-pencil-outline" variant="tonal" color="indigo-darken-2" class="text-none" @click="startEdit">Edit</v-btn>
              <div v-else class="flex gap-2">
                <v-btn variant="text" class="text-none" :disabled="savingTenant" @click="cancelEdit">Cancel</v-btn>
                <v-btn type="submit" color="indigo-darken-2" variant="flat" class="text-none" :loading="savingTenant" :disabled="savingTenant">Save</v-btn>
              </div>
            </div>
            <v-row dense>
              <v-col cols="12" md="6">
                <v-text-field v-model="selectedTenant.tenant_name" label="Tenant Name" :rules="nameRules" variant="underlined" />
              </v-col>
              <v-col cols="12" md="6">
                <v-select v-model="selectedTenant.status" :items="statusOptions" label="Status" variant="underlined" />
              </v-col>
              <v-col cols="12" md="6">
                <v-autocomplete v-model="selectedTenant.located_country" :items="countryOptions" label="Located Country" variant="underlined" :clearable="editMode" />
              </v-col>
              <v-col cols="12" md="6">
                <v-autocomplete
                    v-model="selectedTenant.parent_company"
                    :items="parentOptions"
                    item-title="tenant_name"
                    item-value="id"
                    label="Parent Company"
                    variant="underlined"
                    :clearable="editMode"
                />
              </v-col>
              <v-col cols="12" md="6">
                <v-text-field v-model="selectedTenant.website" label="Website" variant="underlined" />
              </v-col>
              <v-col cols="12" md="6">
                <v-text-field v-model="selectedTenant.email" label="Email" :rules="emailRules" variant="underlined" />
              </v-col>
            </v-row>
          </v-form>
        </v-card-text>
      </v-card>
    </v-dialog>
  </section>
</template>

<style scoped>
.tenant-page,
.tenant-dialog {
  --tenant-divider: rgba(var(--v-theme-on-surface), 0.12);
  --tenant-muted: rgba(var(--v-theme-on-surface), 0.7);
  --tenant-tint: rgba(99, 102, 241, 0.12);
}

.tenant-page {
  min-height: 100%;
  padding: clamp(1rem, 3vw, 2.5rem);
  background: color-mix(in srgb, rgb(var(--v-theme-background)), #6276a0 5%);
  color: rgb(var(--v-theme-on-background));
}

.tenant-shell {
  max-width: 90rem;
  margin-inline: auto;
  container-type: inline-size;
}

.tenant-heading,
.tenant-pagination,
.tenant-dialog-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
}

.tenant-heading {
  flex-wrap: wrap;
  margin-block-end: 1.4rem;
}

.tenant-heading h1,
.tenant-dialog-header h2 {
  margin: 0;
  font-weight: 750;
  letter-spacing: -0.03em;
  overflow-wrap: anywhere;
}

.tenant-heading h1 {
  font-size: clamp(1.75rem, 4vw, 2.5rem);
  line-height: 1.15;
}

.tenant-directory {
  border: 1px solid var(--tenant-divider);
  border-radius: 1.15rem;
  border-top: 3px solid #5252bd;
  background: rgb(var(--v-theme-surface));
  color: rgb(var(--v-theme-on-surface));
  box-shadow: 0 2px 10px rgba(15, 23, 42, 0.06);
}

.tenant-row-actions,
.tenant-pager,
.tenant-page-size,
.tenant-identity,
.tenant-detail-title {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.tenant-heading .v-btn,
.tenant-row-actions .v-btn,
.tenant-pager .v-btn,
.tenant-dialog-actions .v-btn {
  min-height: 44px;
}

.tenant-list-state {
  display: grid;
  justify-items: start;
  gap: 0.75rem;
  padding: 1.25rem;
}

.tenant-list-state .v-skeleton-loader {
  width: 100%;
}

.tenant-table {
  width: 100%;
  border-collapse: collapse;
  text-align: start;
  font-size: 0.875rem;
}

.tenant-table th,
.tenant-table td {
  padding: 0.8rem clamp(0.45rem, 1.25cqw, 1rem);
  text-align: start;
  overflow-wrap: anywhere;
}

.tenant-table thead {
  background: rgba(var(--v-theme-on-surface), 0.035);
}

.tenant-table thead th,
.tenant-mobile-label {
  color: var(--tenant-muted);
  font-size: 0.77rem;
  font-weight: 650;
}

.tenant-table tbody tr + tr {
  border-top: 1px solid var(--tenant-divider);
}

.tenant-identity,
.tenant-detail-title {
  gap: 0.7rem;
  min-width: 0;
}

.tenant-avatar {
  flex: none;
  background: var(--tenant-tint);
  color: rgb(var(--v-theme-on-surface));
  font-weight: 700;
}

.tenant-name,
.tenant-dates {
  display: grid;
  gap: 0.12rem;
  min-width: 0;
}

.tenant-name strong {
  font-size: 0.95rem;
  line-height: 1.25;
}

.tenant-name small,
.tenant-dates small,
.tenant-page-range,
.tenant-page-size,
.tenant-dialog-header p {
  color: var(--tenant-muted);
  font-weight: 400;
}

.tenant-number,
.tenant-page-number,
.tenant-page-range {
  font-variant-numeric: tabular-nums;
}

.tenant-table .tenant-actions-heading {
  text-align: end;
}

.tenant-row-actions {
  justify-content: flex-end;
  flex-wrap: wrap;
  gap: 0.15rem;
}

.tenant-mobile-label,
.tenant-mobile-sort {
  display: none;
}

.tenant-sort-button {
  display: inline-flex;
  align-items: center;
  gap: 0.2rem;
  min-height: 28px;
  font: inherit;
  white-space: nowrap;
}

.tenant-sort-button .mdi {
  opacity: 0.55;
}

.tenant-sort-button:hover,
.tenant-sort-active {
  color: rgb(var(--v-theme-on-surface));
}

.tenant-sort-active .mdi {
  color: #5252bd;
  opacity: 1;
}

.tenant-link {
  width: fit-content;
  max-width: 100%;
  color: inherit;
  text-align: start;
  text-decoration: none;
  overflow-wrap: anywhere;
}

.tenant-link:hover {
  color: #5252bd;
  text-decoration: underline;
}

.tenant-link:focus-visible,
.tenant-sort-button:focus-visible {
  outline: 2px solid #6366f1;
  outline-offset: 2px;
  border-radius: 0.25rem;
}

.tenant-country .fi {
  margin-inline-end: 0.3rem;
  border-radius: 2px;
  box-shadow: 0 0 0 1px var(--tenant-divider);
}

.tenant-date {
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.tenant-table-refreshing {
  opacity: 0.55;
  transition: opacity 140ms ease;
}

.tenant-pagination {
  flex-wrap: wrap;
  padding: 0.75rem 1rem;
  border-top: 1px solid var(--tenant-divider);
  font-size: 0.85rem;
}

.tenant-page-size select,
.tenant-mobile-sort select {
  min-height: 44px;
  padding-inline: 0.5rem;
  border: 1px solid var(--tenant-divider);
  border-radius: 0.5rem;
  color: rgb(var(--v-theme-on-surface));
  background: rgb(var(--v-theme-surface));
}

.tenant-pager {
  gap: 0.15rem;
}

.tenant-dialog.v-card {
  border-radius: 1rem;
}

.tenant-dialog-header {
  padding: 1rem 1.25rem;
  border-bottom: 1px solid var(--tenant-divider);
}

.tenant-dialog-header h2 {
  font-size: 1.35rem;
  line-height: 1.25;
}

.tenant-dialog-header p {
  margin: 0.2rem 0 0;
  font-size: 0.875rem;
  overflow-wrap: anywhere;
}

.tenant-dialog-actions {
  justify-content: flex-end;
  padding: 0.75rem 1.25rem;
  border-top: 1px solid var(--tenant-divider);
}

.tenant-dialog-body {
  overflow-x: hidden;
}

@container (max-width: 830px) {
  .tenant-table,
  .tenant-table tbody {
    display: block;
  }

  .tenant-table thead {
    display: none;
  }

  .tenant-mobile-sort {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    padding: 0.75rem 0.75rem 0;
    color: var(--tenant-muted);
    font-size: 0.85rem;
  }

  .tenant-table tbody {
    display: grid;
    gap: 0.7rem;
    padding: 0.75rem;
  }

  .tenant-table tbody tr,
  .tenant-table tbody tr + tr {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.75rem;
    padding: 0.85rem;
    border: 1px solid var(--tenant-divider);
    border-radius: 0.85rem;
  }

  .tenant-table tbody th,
  .tenant-table tbody td {
    display: block;
    padding: 0;
  }

  .tenant-table .tenant-identity-cell,
  .tenant-table .tenant-actions-cell {
    grid-column: 1 / -1;
  }

  .tenant-table .tenant-actions-cell {
    padding-top: 0.35rem;
    border-top: 1px solid var(--tenant-divider);
  }

  .tenant-mobile-label {
    display: block;
    margin-bottom: 0.22rem;
  }
}

@container (max-width: 510px) {
  .tenant-pager {
    margin-inline-start: auto;
  }
}

.tenant-heading-title {
  display: flex;
  align-items: center;
  gap: 0.85rem;
}

.tenant-heading-title p {
  margin-block: 0.25rem 0;
  color: var(--tenant-muted);
  font-size: 0.875rem;
}

.tenant-heading-icon {
  display: grid;
  place-items: center;
  width: 3rem;
  height: 3rem;
  border: 1px solid var(--tenant-divider);
  border-radius: 0.85rem;
  background: var(--tenant-tint);
}

.tenant-add-button {
  border-radius: 0.65rem;
}

.tenant-table tbody tr:hover,
.tenant-table tbody tr:focus-within {
  background: rgba(var(--v-theme-on-surface), 0.026);
}

.tenant-table tbody tr {
  transition: background-color 140ms ease;
}

.tenant-empty-state {
  min-height: 13rem;
  align-content: center;
  justify-items: center;
  color: var(--tenant-muted);
  text-align: center;
}

.tenant-section-heading,
.tenant-section-title {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.55rem;
}

.tenant-section-heading {
  justify-content: space-between;
  margin-bottom: 1.1rem;
}

.tenant-section-heading h3 {
  margin: 0;
  font-size: 1rem;
  font-weight: 700;
}

.tenant-dialog-body {
  background: color-mix(in srgb, rgb(var(--v-theme-surface)), #6276a0 2%);
}

.tenant-dialog-header .v-btn {
  flex: none;
}

@container (max-width: 510px) {
  .tenant-pagination {
    gap: 0.5rem;
  }

  .tenant-pager {
    justify-content: space-between;
    width: 100%;
    margin-inline-start: 0;
  }
}
</style>
