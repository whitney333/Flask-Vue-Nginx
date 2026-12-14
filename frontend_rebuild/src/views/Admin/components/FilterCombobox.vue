<script setup>
import { computed, nextTick, ref, useId } from "vue";

// Searchable single-select styled with Tailwind. Emits null when cleared.
const props = defineProps({
  label: { type: String, required: true },
  options: { type: Array, default: () => [] }, // [{ value, label }]
  placeholder: { type: String, default: "All" },
  loading: { type: Boolean, default: false },
});
const model = defineModel({ type: String, default: null });

const id = useId();
const listbox = ref(null);
const open = ref(false);
const query = ref(null); // null = not typing, so the selected label is shown
const activeIndex = ref(-1);

const selectedLabel = computed(() => props.options.find((option) => option.value === model.value)?.label ?? "");
const inputValue = computed(() => query.value ?? selectedLabel.value);
const matches = computed(() => {
  const term = query.value?.trim().toLowerCase();
  return term ? props.options.filter((option) => option.label.toLowerCase().includes(term)) : props.options;
});

const close = () => {
  open.value = false;
  query.value = null;
  activeIndex.value = -1;
};

const select = (value) => {
  model.value = value;
  close();
};

const onInput = (event) => {
  query.value = event.target.value;
  open.value = true;
  activeIndex.value = query.value.trim() && matches.value.length ? 0 : -1;
  if (!query.value) model.value = null;
};

const move = async (step) => {
  if (!open.value) {
    open.value = true;
  }
  const count = matches.value.length;
  if (!count) return;
  activeIndex.value = activeIndex.value < 0
    ? (step > 0 ? 0 : count - 1)
    : (activeIndex.value + step + count) % count;
  await nextTick();
  listbox.value?.querySelector('[data-active="true"]')?.scrollIntoView({ block: "nearest" });
};

// Enter picks the highlighted option; with the list closed it submits the form as usual.
const onEnter = (event) => {
  if (!open.value) return;
  const option = matches.value[activeIndex.value];
  if (option) {
    event.preventDefault();
    select(option.value);
  } else if (query.value?.trim()) {
    event.preventDefault();
  } else {
    close();
  }
};
</script>

<template>
  <div class="flex min-w-0 flex-col">
    <label :for="id" class="mb-1 text-sm font-medium text-gray-700">{{ label }}</label>
    <div class="relative">
      <input
        :id="id"
        type="text"
        role="combobox"
        autocomplete="off"
        aria-autocomplete="list"
        :aria-expanded="open"
        :aria-controls="`${id}-list`"
        :aria-activedescendant="open && activeIndex >= 0 ? `${id}-option-${activeIndex}` : undefined"
        :value="inputValue"
        :disabled="loading"
        :placeholder="loading ? 'Loading...' : placeholder"
        class="h-11 w-full rounded-lg pl-3 pr-16 text-sm text-gray-700 ring-1 ring-inset ring-gray-300 transition placeholder:text-gray-500 focus:outline-none focus:ring-2 focus:ring-indigo-500 disabled:bg-gray-50"
        @click="open = true"
        @input="onInput"
        @blur="close"
        @keydown.down.prevent="move(1)"
        @keydown.up.prevent="move(-1)"
        @keydown.enter="onEnter"
        @keydown.esc="close"
      />
      <button
        v-if="model"
        type="button"
        :aria-label="`Clear ${label}`"
        class="absolute inset-y-0 right-8 px-1 text-gray-500 hover:text-gray-700"
        @mousedown.prevent
        @click="select(null)"
      >
        <i class="mdi mdi-close-circle" aria-hidden="true"></i>
      </button>
      <span class="pointer-events-none absolute inset-y-0 right-3 flex items-center text-gray-500" aria-hidden="true">
        <i class="mdi mdi-menu-down text-xl"></i>
      </span>

      <!-- mousedown.prevent keeps focus in the input so blur does not close the list first -->
      <ul
        v-show="open"
        :id="`${id}-list`"
        ref="listbox"
        role="listbox"
        :aria-label="label"
        class="absolute z-20 mt-1 max-h-60 w-full overflow-y-auto rounded-lg bg-white py-1 shadow-lg ring-1 ring-gray-200"
        @mousedown.prevent
      >
        <li
          v-for="(option, index) in matches"
          :id="`${id}-option-${index}`"
          :key="option.value"
          role="option"
          :aria-selected="option.value === model"
          :data-active="index === activeIndex"
          class="cursor-pointer px-3 py-2 text-sm hover:bg-indigo-50"
          :class="[
            option.value === model ? 'font-medium text-indigo-700' : 'text-gray-700',
            index === activeIndex ? 'bg-indigo-50' : '',
          ]"
          @click="select(option.value)"
        >
          {{ option.label }}
        </li>
        <li v-if="!matches.length" role="presentation" class="px-3 py-2 text-sm text-gray-500">No matches</li>
      </ul>
    </div>
  </div>
</template>
