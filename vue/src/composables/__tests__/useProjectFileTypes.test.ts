import { describe, it, expect, vi } from 'vitest';
import { ref } from 'vue';
import { useProjectFileTypes } from '../useProjectFileTypes';

vi.mock('vue-i18n', () => ({
  useI18n: () => ({
    t: (_key: string, defaultValue: string) => defaultValue,
    locale: { value: 'en' },
  }),
}));

describe('useProjectFileTypes', () => {
  it('always includes "Other" option', () => {
    const project = ref({ configuration: { file_types: [] } }) as any;
    const { projectFileTypes } = useProjectFileTypes(project);

    expect(projectFileTypes.value).toContainEqual(
      expect.objectContaining({
        value: null,
        label: 'Other',
      }),
    );
  });

  describe('configuration provided', () => {
    const configuredProject = ref({
      configuration: {
        file_types: [
          {
            code: 'plan',
            title: { en: 'Project Plan' },
            uploadable: ['student', 'office'],
          },
          {
            code: 'budget',
            title: { en: 'Budget' },
            uploadable: ['office'],
          },
        ],
      },
    }) as any;

    it('returns all types if no user role specified', () => {
      const { projectFileTypes } = useProjectFileTypes(configuredProject);
      // Other + 2 configured
      expect(projectFileTypes.value).toHaveLength(3);
    });

    it('filters by user role', () => {
      const { projectFileTypes } = useProjectFileTypes(configuredProject, 'student');
      const codes = projectFileTypes.value.map((t) => t.value);

      expect(codes).toContain('plan');
      expect(codes).not.toContain('budget');
    });

    it('returns empty list (except Other) if no types match role', () => {
      const { projectFileTypes } = useProjectFileTypes(configuredProject, 'place'); // place is not in any uploadable
      const codes = projectFileTypes.value.map((t) => t.value);

      expect(codes).toEqual([null]);
    });
  });
});
