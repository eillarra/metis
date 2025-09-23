<template>
  <q-btn :loading="loading" :disabled="disabled || loading" @click="$emit('click')" v-bind="$attrs" />
</template>

<script setup lang="ts">
interface Props {
  loading?: boolean;
  disabled?: boolean;
}

withDefaults(defineProps<Props>(), {
  loading: false,
  disabled: false,
});

defineEmits<{
  click: [];
}>();

defineOptions({
  inheritAttrs: false,
});
</script>
