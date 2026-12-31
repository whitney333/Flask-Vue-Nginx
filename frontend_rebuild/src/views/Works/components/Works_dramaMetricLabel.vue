<script setup>
    defineProps({
        // name of the metric in the "drama" translations, "<metric>_hint" explains it
        metric: { type: String, required: true },
        detail: { type: String, default: '' },
    })
</script>

<template>
    <v-tooltip location="top" max-width="260" open-on-click>
        <template #activator="{ props: tooltipProps }">
            <button
                v-bind="tooltipProps"
                type="button"
                class="inline-flex cursor-help items-center gap-1 rounded text-left text-xs text-gray-500 transition-colors hover:text-gray-900"
            >
                {{ $t(`drama.${metric}`) }}
                <v-icon icon="mdi-information-outline" size="12" aria-hidden="true" />
            </button>
        </template>
        <div>{{ $t(`drama.${metric}_hint`) }}</div>
        <div v-if="detail">{{ detail }}</div>
    </v-tooltip>
</template>
