<script setup lang="ts">
defineProps<{
  title: string
  subtitle?: string
  kicker?: string
}>()
</script>

<template>
  <header class="page-header">
    <div class="page-heading">
      <p v-if="kicker" class="page-kicker">{{ kicker }}</p>
      <h2>{{ title }}</h2>
      <p v-if="subtitle" class="page-subtitle">{{ subtitle }}</p>
    </div>
    <div class="page-actions">
      <slot name="actions" />
    </div>
  </header>
</template>

<style scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-end;
  padding: 2px 2px 10px;
}

.page-heading h2 {
  margin: 0;
  font-size: clamp(26px, 2.8vw, 36px);
  font-weight: 600;
  line-height: 1.1;
  letter-spacing: -0.03em;
  font-family: var(--font-sans);
  color: var(--text);
}

.page-kicker {
  margin: 0 0 6px;
  font-size: 12px;
  font-weight: 500;
  letter-spacing: 0.025em;
  text-transform: uppercase;
  color: var(--color-focus);
}

.page-subtitle {
  margin: 6px 0 0;
  max-width: 760px;
  color: var(--text-muted);
  font-size: 15px;
  line-height: 1.5;
}

.page-actions {
  display: flex;
  gap: 10px;
  align-items: center;
  flex-wrap: wrap;
}

@media (max-width: 860px) {
  .page-header {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
