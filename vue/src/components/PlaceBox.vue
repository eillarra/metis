<template>
  <info-box v-if="place" :title="title || $t('place')">
    <div v-if="showName" class="text-subtitle1 text-weight-medium">
      <strong>{{ place.name }}</strong>
    </div>

    <div v-if="place.addresses?.length" class="q-mt-md">
      <div class="text-caption text-grey-7 q-mb-xs">{{ $t('address', place.addresses.length) }}</div>
      <div v-for="address in place.addresses" :key="address.id" class="row no-wrap items-start q-mb-sm">
        <div>
          {{ address.address }}<br />
          {{ address.postcode }} {{ address.city }}
        </div>
        <q-space />
        <a
          v-if="address.mapbox_feature"
          @click.stop
          :href="`https://www.google.com/maps/place/${address.mapbox_feature.center[1]}+${address.mapbox_feature.center[0]}`"
          target="_blank"
          class="q-ml-md inherit"
        >
          <q-icon :name="iconMap" size="xs" />
        </a>
      </div>
    </div>

    <div v-if="place.phone_numbers?.length" class="q-mt-md">
      <div class="text-caption text-grey-7 q-mb-xs">
        {{ $t('field.phone_number', place.phone_numbers.length) }}
      </div>
      <div v-for="phone in place.phone_numbers" :key="phone.id" class="row items-center q-gutter-x-xs">
        <q-icon :name="iconPhone" size="14px" color="ugent" />
        <span>{{ phone.number }}</span>
        <span v-if="phone.type" class="text-grey-7">({{ $t(`phone_type.${phone.type}`).toLocaleLowerCase() }})</span>
      </div>
    </div>
  </info-box>
</template>

<script setup lang="ts">
import InfoBox from '@/components/InfoBox.vue';

import { iconMap, iconPhone } from '@/icons';

withDefaults(
  defineProps<{
    place: Place;
    showName?: boolean;
    title?: string;
  }>(),
  { showName: true },
);
</script>
