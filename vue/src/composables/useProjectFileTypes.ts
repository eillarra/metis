import { computed, type ComputedRef, type Ref } from 'vue';
import { useI18n } from 'vue-i18n';

/**
 * Composable for project file types with user role filtering.
 */
export function useProjectFileTypes(
  project: ComputedRef<Project | undefined> | Ref<Project | undefined>,
  userRole?: UserRole,
): {
  projectFileTypes: ComputedRef<FileTypeOption[]>;
} {
  const { locale, t } = useI18n();

  const projectFileTypes = computed<FileTypeOption[]>(() => {
    const options: FileTypeOption[] = [];

    options.push({
      value: null,
      label: t('other', 'Other'),
      accept: '.pdf',
      visibility: [],
      date_select: false,
      allow_public_access: false,
      extra_tags: [],
    });

    const configuredFileTypes = project.value?.configuration?.file_types || [];

    if (configuredFileTypes.length > 0) {
      const configuredTypes = configuredFileTypes
        .filter((fileType: FileTypeConfig) => {
          if (userRole && fileType.uploadable && !fileType.uploadable.includes(userRole)) {
            return false;
          }

          return true;
        })
        .map((fileType: FileTypeConfig) => ({
          value: fileType.code,
          label: fileType.title[locale.value as 'en' | 'nl'] || fileType.title.en,
          accept: fileType.accept || '.pdf',
          visibility: fileType.visibility,
          uploadable: fileType.uploadable,
          date_select: false,
          allow_public_access: fileType.allow_public_access || false,
          extra_tags: fileType.extra_tags || [],
        }));

      options.push(...configuredTypes);
    }

    return options;
  });

  return {
    projectFileTypes,
  };
}
