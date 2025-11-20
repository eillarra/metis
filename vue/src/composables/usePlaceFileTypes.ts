import { computed, type ComputedRef, type Ref } from 'vue';
import { useI18n } from 'vue-i18n';

/**
 * Composable for place file types with user role filtering.
 */
export function usePlaceFileTypes(
  project: ComputedRef<Project | undefined> | Ref<Project | undefined>,
  userRole?: UserRole,
): {
  placeFileTypes: ComputedRef<FileTypeOption[]>;
} {
  const { locale, t } = useI18n();

  const placeFileTypes = computed<FileTypeOption[]>(() => {
    const options: FileTypeOption[] = [];

    options.push({
      value: null,
      label: t('other', 'Other'),
      accept: '.pdf',
      visibility: [],
      date_select: false,
      extra_tags: [],
    });

    const configuredFileTypes = project.value?.configuration?.places?.file_types || [];

    if (configuredFileTypes.length > 0) {
      const configuredTypes = configuredFileTypes
        .filter((fileType) => {
          if (userRole && fileType.uploadable && !fileType.uploadable.includes(userRole)) {
            return false;
          }

          if (userRole === 'student') {
            return fileType.extra_tags?.includes('_allow_from:internship') || false;
          }

          return true;
        })
        .map((fileType) => ({
          value: fileType.code,
          label: fileType.title[locale.value as 'en' | 'nl'] || fileType.title.en,
          accept: fileType.accept,
          visibility: fileType.visibility,
          uploadable: fileType.uploadable,
          date_select: fileType.date_select,
          extra_tags: fileType.extra_tags,
        }));

      options.push(...configuredTypes);
    } else {
      const fallbackTypes: FileTypeOption[] = [
        {
          value: 'risicoanalyse',
          label: t('form.file.type.risicoanalyse', 'Risk analysis'),
          accept: '.pdf',
          visibility: ['place', 'student'],
          uploadable: ['office', 'place', 'student'],
          date_select: false,
          extra_tags: ['_allow_from:internship'],
        },
        {
          value: 'raamovereenkomst',
          label: t('form.file.type.raamovereenkomst', 'Framework agreement'),
          accept: '.pdf',
          visibility: ['place'],
          uploadable: ['office'],
          date_select: false,
          extra_tags: [],
        },
      ];

      const filteredFallbackTypes = fallbackTypes.filter((fileType) => {
        if (userRole && fileType.uploadable && !fileType.uploadable.includes(userRole)) {
          return false;
        }

        if (userRole === 'student') {
          return fileType.extra_tags?.includes('_allow_from:internship') || false;
        }

        return true;
      });

      options.push(...filteredFallbackTypes);
    }

    return options;
  });

  return {
    placeFileTypes,
  };
}
