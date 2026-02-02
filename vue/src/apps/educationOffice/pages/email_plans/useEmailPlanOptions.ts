import { computed } from 'vue';
import { useI18n } from 'vue-i18n';

export function useEmailPlanOptions() {
  const { t } = useI18n();

  const targetTypes = computed<Record<string, string>>(() => ({
    students: t('student', 9),
    students_with_internship: t('students_with_internship'),
    contacts: t('contact', 9),
    contacts_with_availability: t('contacts_with_availability'),
    contacts_with_internship: t('contacts_connected_to_internship'),
  }));

  const targetTypeOptions = computed(() =>
    Object.entries(targetTypes.value).map(([value, label]) => ({
      label,
      value,
    })),
  );

  function getTargetTypeLabel(type: string): string {
    return targetTypes.value[type] || type;
  }

  return {
    targetTypeOptions,
    getTargetTypeLabel,
  };
}
