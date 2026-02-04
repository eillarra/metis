import { computed, type ComputedRef, type Ref } from 'vue';

interface FormDefinitionResult {
  formTitle: ComputedRef<string>;
  formDescription: ComputedRef<string | null>;
  taskCta: ComputedRef<string | null>;
  triageQuestion: ComputedRef<string | null>;
}

/**
 * Composable for extracting translated form definition fields.
 *
 * Provides computed properties for title, description, CTA, and triage question
 * based on the current locale.
 *
 * @param definition - The form definition containing translatable fields.
 * @param locale - Current locale code ('en' or 'nl').
 * @returns Computed translated strings for form display.
 */
export function useFormDefinition(
  definition: ComputedRef<TopsFormDefinition | CustomFormDefinition> | Ref<TopsFormDefinition | CustomFormDefinition>,
  locale: ComputedRef<string> | Ref<string>,
): FormDefinitionResult {
  const lang = computed(() => locale.value as 'en' | 'nl');

  const formTitle = computed<string>(() => {
    const def = definition.value;
    if ('title' in def && def.title) {
      return def.title[lang.value] || def.title.en || 'Form';
    }
    return 'Form';
  });

  const formDescription = computed<string | null>(() => {
    const def = definition.value;
    if ('description' in def && def.description) {
      return def.description[lang.value] || def.description.en || null;
    }
    return null;
  });

  const taskCta = computed<string | null>(() => {
    const def = definition.value;
    if ('task_cta' in def && def.task_cta) {
      return def.task_cta[lang.value] || def.task_cta.en || null;
    }
    return null;
  });

  const triageQuestion = computed<string | null>(() => {
    const def = definition.value as TopsFormDefinition;
    if (def.triage_question) {
      return def.triage_question[lang.value] || def.triage_question.en || null;
    }
    return null;
  });

  return {
    formTitle,
    formDescription,
    taskCta,
    triageQuestion,
  };
}
