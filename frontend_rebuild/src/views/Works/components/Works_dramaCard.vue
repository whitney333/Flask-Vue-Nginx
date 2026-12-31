<script setup>
    import { computed, ref } from 'vue';
    import { useI18n } from 'vue-i18n';
    import WorksDramaMetricLabel from '@/views/Works/components/Works_dramaMetricLabel.vue';

    const { t, te } = useI18n()

    const props = defineProps({
        drama: { type: Object, required: true },
    })

    // "unknown" is left out on purpose: no label is shown for it
    const STATUS = {
        upcoming: { key: 'drama.status_upcoming', color: 'bg-blue-50 text-blue-700' },
        on_air: { key: 'drama.status_on_air', color: 'bg-amber-50 text-amber-800' },
        completed: { key: 'drama.status_completed', color: 'bg-gray-100 text-gray-600' },
    }

    const imageFailed = ref(false)

    const title = computed(() => props.drama.name || props.drama.name_in_korean || '-')
    const koreanTitle = computed(() => {
        const name = props.drama.name_in_korean
        return name && name !== title.value ? name : ''
    })

    const status = computed(() => STATUS[props.drama.status])

    // ===== scores: a missing metric is null, 0 is a real value =====
    const score = computed(() => props.drama.score)

    const formatHeat = (value) => value == null ? '–' : value.toFixed(1)
    const formatRatio = (value) => value == null ? '–' : `${value.toFixed(2)}×`

    // heat is a 0-100 score, so it is also its position on the bar
    const toPercent = (value) => `${Math.min(100, Math.max(0, value))}%`

    const languageName = (code) => te(`drama.lang_${code}`) ? t(`drama.lang_${code}`) : code

    // compare the rounded value, so "1.00×" never gets an arrow
    const momentumTrend = computed(() => {
        const value = score.value?.momentum
        const rounded = value == null ? 1 : Number(value.toFixed(2))
        if (rounded > 1) return { icon: 'mdi-arrow-up', color: 'bg-emerald-50 text-emerald-700' }
        if (rounded < 1) return { icon: 'mdi-arrow-down', color: 'bg-rose-50 text-rose-700' }
        return { icon: '', color: 'bg-gray-200 text-gray-700' }
    })

    const heatDetail = computed(() => {
        const date = score.value?.as_of
        return date ? t('drama.as_of', { date }) : ''
    })

    // the peak week belongs to one language, not to the combined score
    const peakDetail = computed(() => {
        const { peak_lang: lang, peak_week_end: date } = score.value || {}
        return lang && date ? t('drama.peak_week', { lang: languageName(lang), date }) : ''
    })

    const burstDetail = computed(() => {
        const lang = score.value?.burst_lang
        return lang ? t('drama.burst_lang', { lang: languageName(lang) }) : ''
    })
</script>

<template>
    <article class="flex h-full flex-col gap-4 rounded-2xl border border-gray-200 bg-white p-4 shadow-sm">

        <!-- ===== DRAMA ===== -->
        <div class="flex gap-4">
            <div class="aspect-[3/4] w-24 shrink-0 self-start overflow-hidden rounded-xl bg-gray-100">
                <img
                    v-if="drama.thumbnail && !imageFailed"
                    :src="drama.thumbnail"
                    alt=""
                    width="96"
                    height="128"
                    loading="lazy"
                    decoding="async"
                    class="h-full w-full object-cover"
                    @error="imageFailed = true"
                />
                <div v-else class="flex h-full w-full items-center justify-center">
                    <v-icon icon="mdi-television-classic" size="32" class="text-gray-300" aria-hidden="true" />
                </div>
            </div>

            <div class="flex min-w-0 flex-1 flex-col items-start">
                <div v-if="status || drama.broadcast_year" class="mb-2 flex flex-wrap items-center gap-2 text-xs">
                    <span v-if="status" :class="status.color" class="rounded-full px-2 py-0.5 font-medium">
                        {{ $t(status.key) }}
                    </span>
                    <span v-if="drama.broadcast_year" class="tabular-nums text-gray-500">
                        {{ drama.broadcast_year }}
                    </span>
                </div>
                <h3 class="w-full break-words text-base font-semibold leading-snug text-gray-900">{{ title }}</h3>
                <div v-if="koreanTitle" class="mt-0.5 w-full break-words text-sm text-gray-500">{{ koreanTitle }}</div>
            </div>
        </div>

        <!-- ===== SCORES ===== -->
        <div v-if="score" class="mt-auto rounded-xl bg-gray-50 p-3">
            <div class="flex items-start justify-between gap-3">
                <div class="flex flex-col items-start">
                    <WorksDramaMetricLabel metric="heat" :detail="heatDetail" />
                    <div class="mt-1 text-3xl font-bold leading-none tabular-nums text-gray-900">
                        {{ formatHeat(score.heat) }}<span
                            v-if="score.heat != null"
                            class="ml-1 text-xs font-normal text-gray-500"
                        >/ 100</span>
                    </div>
                </div>
                <div class="flex flex-col items-end">
                    <WorksDramaMetricLabel metric="momentum" />
                    <div
                        :class="momentumTrend.color"
                        class="mt-1 inline-flex items-center gap-0.5 rounded-full px-2 py-1 text-sm font-semibold leading-none tabular-nums"
                    >
                        <v-icon v-if="momentumTrend.icon" :icon="momentumTrend.icon" size="14" aria-hidden="true" />
                        {{ formatRatio(score.momentum) }}
                    </div>
                </div>
            </div>

            <!-- the numbers are in the text, the bar only compares them -->
            <div class="relative my-3 h-2 rounded-full bg-gray-200" aria-hidden="true">
                <div
                    v-if="score.heat != null"
                    class="h-full rounded-full bg-indigo-600"
                    :style="{ width: toPercent(score.heat) }"
                />
                <div
                    v-if="score.peak_heat != null"
                    class="absolute -inset-y-1 w-1 -translate-x-1/2 rounded-full bg-gray-900 ring-2 ring-gray-50"
                    :style="{ left: toPercent(score.peak_heat) }"
                />
            </div>

            <div class="flex items-center justify-between gap-3">
                <div class="flex flex-wrap items-center gap-x-1.5">
                    <!-- same mark as on the bar -->
                    <span v-if="score.peak_heat != null" class="h-3 w-1 rounded-full bg-gray-900" aria-hidden="true" />
                    <WorksDramaMetricLabel metric="peak_heat" :detail="peakDetail" />
                    <span class="text-sm font-semibold tabular-nums text-gray-900">{{ formatHeat(score.peak_heat) }}</span>
                </div>
                <div class="flex flex-wrap items-center justify-end gap-x-1.5">
                    <WorksDramaMetricLabel metric="burst" :detail="burstDetail" />
                    <span class="text-sm font-semibold tabular-nums text-gray-900">{{ formatRatio(score.burst) }}</span>
                </div>
            </div>
        </div>

        <div v-else class="flex flex-1 items-center justify-center rounded-xl bg-gray-50 p-4 text-sm text-gray-500">
            {{ $t('drama.no_score') }}
        </div>
    </article>
</template>
