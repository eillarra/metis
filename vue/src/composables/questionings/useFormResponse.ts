import { computed, ref, type ComputedRef, type Ref } from 'vue';

interface FormResponseResult<T extends CustomFormResponse> {
  responses: Ref<CustomFormResponse[]>;
  existingResponse: ComputedRef<T | undefined>;
  saving: Ref<boolean>;
  save: (data: Record<string, unknown>) => Promise<T>;
}

/**
 * Composable for managing form response state and persistence.
 *
 * Handles both creating new responses and updating existing ones.
 *
 * @param apiEndpoint - The API endpoint for creating new responses.
 * @param questioningId - The ID of the questioning this response belongs to.
 * @param initialResponses - Initial response data.
 * @param api - The API client with get/post/put methods.
 * @returns Response state and save function.
 */
export function useFormResponse<T extends CustomFormResponse>(
  apiEndpoint: ComputedRef<ApiEndpoint> | Ref<ApiEndpoint>,
  questioningId: ComputedRef<number> | Ref<number>,
  initialResponses: CustomFormResponse[],
  api: {
    post: (url: string, data: unknown) => Promise<{ data: T }>;
    put: (url: string, data: unknown) => Promise<{ data: T }>;
  },
): FormResponseResult<T> {
  const responses = ref<CustomFormResponse[]>(initialResponses);
  const saving = ref(false);

  const existingResponse = computed<T | undefined>(() => {
    return responses.value.find((response) => response.questioning === questioningId.value) as T | undefined;
  });

  async function save(data: Record<string, unknown>): Promise<T> {
    saving.value = true;

    try {
      if (existingResponse.value) {
        const res = await api.put(existingResponse.value.self, {
          data,
          questioning: existingResponse.value.questioning,
        });
        const idx = responses.value.findIndex((r) => r.id === res.data.id);
        responses.value[idx] = res.data;
        return res.data;
      } else {
        const res = await api.post(apiEndpoint.value, {
          data,
          questioning: questioningId.value,
        });
        responses.value.push(res.data);
        return res.data;
      }
    } finally {
      saving.value = false;
    }
  }

  return {
    responses,
    existingResponse,
    saving,
    save,
  };
}
