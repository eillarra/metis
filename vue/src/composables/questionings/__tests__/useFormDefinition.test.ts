import { describe, it, expect } from 'vitest';
import { ref } from 'vue';

import { useFormDefinition } from '../useFormDefinition';

function createTopsDefinition(overrides: Partial<TopsFormDefinition> = {}): TopsFormDefinition {
  return {
    type: 'project_places',
    num_tops: 5,
    constraints: [],
    require_motivation: false,
    ...overrides,
  } as TopsFormDefinition;
}

describe('useFormDefinition', () => {
  describe('formTitle', () => {
    it('returns default title when none provided', () => {
      const definition = ref(createTopsDefinition());
      const locale = ref('en');

      const { formTitle } = useFormDefinition(definition, locale);

      expect(formTitle.value).toBe('Form');
    });

    it('returns English title when locale is en', () => {
      const definition = ref(
        createTopsDefinition({
          title: { en: 'English Title', nl: 'Dutch Title' },
        }),
      );
      const locale = ref('en');

      const { formTitle } = useFormDefinition(definition, locale);

      expect(formTitle.value).toBe('English Title');
    });

    it('returns Dutch title when locale is nl', () => {
      const definition = ref(
        createTopsDefinition({
          title: { en: 'English Title', nl: 'Dutch Title' },
        }),
      );
      const locale = ref('nl');

      const { formTitle } = useFormDefinition(definition, locale);

      expect(formTitle.value).toBe('Dutch Title');
    });

    it('is reactive to locale changes', () => {
      const definition = ref(
        createTopsDefinition({
          title: { en: 'English Title', nl: 'Dutch Title' },
        }),
      );
      const locale = ref('en');

      const { formTitle } = useFormDefinition(definition, locale);

      expect(formTitle.value).toBe('English Title');

      locale.value = 'nl';

      expect(formTitle.value).toBe('Dutch Title');
    });
  });

  describe('formDescription', () => {
    it('returns null when no description provided', () => {
      const definition = ref(createTopsDefinition());
      const locale = ref('en');

      const { formDescription } = useFormDefinition(definition, locale);

      expect(formDescription.value).toBeNull();
    });

    it('returns translated description', () => {
      const definition = ref(
        createTopsDefinition({
          description: { en: 'Please select your preferences', nl: 'Selecteer uw voorkeuren' },
        }),
      );
      const locale = ref('nl');

      const { formDescription } = useFormDefinition(definition, locale);

      expect(formDescription.value).toBe('Selecteer uw voorkeuren');
    });
  });

  describe('taskCta', () => {
    it('returns null when no CTA provided', () => {
      const definition = ref(createTopsDefinition());
      const locale = ref('en');

      const { taskCta } = useFormDefinition(definition, locale);

      expect(taskCta.value).toBeNull();
    });

    it('returns translated CTA', () => {
      const definition = ref(
        createTopsDefinition({
          task_cta: { en: 'Complete form', nl: 'Formulier invullen' },
        }),
      );
      const locale = ref('en');

      const { taskCta } = useFormDefinition(definition, locale);

      expect(taskCta.value).toBe('Complete form');
    });
  });

  describe('triageQuestion', () => {
    it('returns null when no triage question provided', () => {
      const definition = ref(createTopsDefinition());
      const locale = ref('en');

      const { triageQuestion } = useFormDefinition(definition, locale);

      expect(triageQuestion.value).toBeNull();
    });

    it('returns translated triage question', () => {
      const definition = ref(
        createTopsDefinition({
          triage_question: { en: 'Do you want to participate?', nl: 'Wilt u deelnemen?' },
        }),
      );
      const locale = ref('nl');

      const { triageQuestion } = useFormDefinition(definition, locale);

      expect(triageQuestion.value).toBe('Wilt u deelnemen?');
    });
  });
});
