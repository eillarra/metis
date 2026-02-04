import { describe, it, expect, vi } from 'vitest';
import { ref } from 'vue';
import { usePlaceFileTypes } from '../usePlaceFileTypes';

vi.mock('vue-i18n', () => ({
  useI18n: () => ({
    t: (_key: string, defaultValue: string) => defaultValue,
    locale: { value: 'en' },
  }),
}));

describe('usePlaceFileTypes', () => {
  it('always includes "Other" option', () => {
    const project = ref({ configuration: { places: { file_types: [] } } }) as any;
    const { placeFileTypes } = usePlaceFileTypes(project);

    expect(placeFileTypes.value).toContainEqual(
      expect.objectContaining({
        value: null,
        label: 'Other',
      }),
    );
  });

  describe('configuration provided', () => {
    const configuredProject = ref({
      configuration: {
        places: {
          file_types: [
            {
              code: 'risk_analysis',
              title: { en: 'Risk Analysis' },
              uploadable: ['place', 'student'],
              extra_tags: ['_allow_from:internship'],
            },
            {
              code: 'contract',
              title: { en: 'Contract' },
              uploadable: ['office'],
              extra_tags: [],
            },
          ],
        },
      },
    }) as any;

    it('returns all types if no user role specified', () => {
      const { placeFileTypes } = usePlaceFileTypes(configuredProject);
      // Other + 2 configured
      expect(placeFileTypes.value).toHaveLength(3);
    });

    it('filters by user role', () => {
      const { placeFileTypes } = usePlaceFileTypes(configuredProject, 'office');
      // Other + contract (office only) + risk_analysis (place, student) -> Wait, logic:
      // if (userRole && fileType.uploadable && !fileType.uploadable.includes(userRole))
      // office is in contract.uploadable.
      // office is NOT in risk_analysis.uploadable.

      // So expects: Other + Contract.
      const codes = placeFileTypes.value.map((t) => t.value);
      expect(codes).toContain('contract');
      expect(codes).not.toContain('risk_analysis');
    });

    it('filters specifically for student role', () => {
      // Student logic:
      // 1. Must be in uploadable
      // 2. Must have _allow_from:internship in extra_tags
      const { placeFileTypes } = usePlaceFileTypes(configuredProject, 'student');
      const codes = placeFileTypes.value.map((t) => t.value);

      expect(codes).toContain('risk_analysis'); // uploadable: student, tag: present
      expect(codes).not.toContain('contract'); // uploadable: office
    });

    it('filters out types for student if tag missing even if uploadable', () => {
      const projectBadTag = ref({
        configuration: {
          places: {
            file_types: [
              {
                code: 'bad_tag',
                title: { en: 'Bad Tag' },
                uploadable: ['student'],
                extra_tags: [], // Missing _allow_from:internship
              },
            ],
          },
        },
      }) as any;

      const { placeFileTypes } = usePlaceFileTypes(projectBadTag, 'student');
      const codes = placeFileTypes.value.map((t) => t.value);
      expect(codes).not.toContain('bad_tag');
    });
  });

  describe('fallback types', () => {
    const emptyProject = ref({ configuration: {} }) as any;

    it('uses fallback types when no configuration exists', () => {
      const { placeFileTypes } = usePlaceFileTypes(emptyProject);
      const codes = placeFileTypes.value.map((t) => t.value);
      // Default fallback types: risicoanalyse, raamovereenkomst
      expect(codes).toContain('risicoanalyse');
      expect(codes).toContain('raamovereenkomst');
    });

    it('filters fallback types for student', () => {
      const { placeFileTypes } = usePlaceFileTypes(emptyProject, 'student');
      const codes = placeFileTypes.value.map((t) => t.value);

      // risicoanalyse: uploadable student, extra_tags: _allow_from:internship -> KEEP
      // raamovereenkomst: uploadable office -> DROP
      expect(codes).toContain('risicoanalyse');
      expect(codes).not.toContain('raamovereenkomst');
    });
  });
});
