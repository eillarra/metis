import { describe, it, expect, vi, beforeEach } from 'vitest';
import { ref } from 'vue';

import { useFormResponse } from '../useFormResponse';

// Simple mock factory - tests don't need full type compliance
function createMockResponse(overrides = {}) {
  return {
    id: 1,
    questioning: 10,
    self: '/api/responses/1',
    object_id: 1,
    data: {},
    updated_at: '2024-01-01',
    updated_by: null,
    ...overrides,
  } as unknown as CustomFormResponse;
}

describe('useFormResponse', () => {
  const mockApi = {
    post: vi.fn(),
    put: vi.fn(),
  };

  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('initializes with provided responses', () => {
    const responses = [createMockResponse()];

    const { responses: result } = useFormResponse(ref('/api/responses'), ref(10), responses, mockApi);

    expect(result.value).toHaveLength(1);
    expect(result.value[0].id).toBe(1);
  });

  it('finds existing response by questioning ID', () => {
    const responses = [
      createMockResponse({ id: 1, questioning: 10 }),
      createMockResponse({ id: 2, questioning: 20, self: '/api/responses/2' }),
    ];

    const { existingResponse } = useFormResponse(ref('/api/responses'), ref(10), responses, mockApi);

    expect(existingResponse.value?.id).toBe(1);
  });

  it('returns undefined when no existing response', () => {
    const responses = [createMockResponse()];

    const { existingResponse } = useFormResponse(ref('/api/responses'), ref(99), responses, mockApi);

    expect(existingResponse.value).toBeUndefined();
  });

  it('creates new response when none exists', async () => {
    const newResponse = createMockResponse({ id: 3, self: '/api/responses/3', data: { tops: [1, 2] } });
    mockApi.post.mockResolvedValue({ data: newResponse });

    const { responses, save } = useFormResponse(ref('/api/responses'), ref(10), [], mockApi);

    const result = await save({ tops: [1, 2] });

    expect(mockApi.post).toHaveBeenCalledWith('/api/responses', {
      data: { tops: [1, 2] },
      questioning: 10,
    });
    expect(result.id).toBe(3);
    expect(responses.value).toHaveLength(1);
  });

  it('updates existing response', async () => {
    const existingResponses = [createMockResponse({ data: { tops: [1] } })];
    const updatedResponse = createMockResponse({ data: { tops: [1, 2, 3] } });
    mockApi.put.mockResolvedValue({ data: updatedResponse });

    const { save } = useFormResponse(ref('/api/responses'), ref(10), existingResponses, mockApi);

    const result = await save({ tops: [1, 2, 3] });

    expect(mockApi.put).toHaveBeenCalledWith('/api/responses/1', {
      data: { tops: [1, 2, 3] },
      questioning: 10,
    });
    expect(result.data).toEqual({ tops: [1, 2, 3] });
  });

  it('sets saving state during save', async () => {
    mockApi.post.mockImplementation(() => new Promise((resolve) => setTimeout(() => resolve({ data: { id: 1 } }), 10)));

    const { saving, save } = useFormResponse(ref('/api/responses'), ref(10), [], mockApi);

    expect(saving.value).toBe(false);

    const savePromise = save({ tops: [1] });

    expect(saving.value).toBe(true);

    await savePromise;

    expect(saving.value).toBe(false);
  });

  it('resets saving state on error', async () => {
    mockApi.post.mockRejectedValue(new Error('Network error'));

    const { saving, save } = useFormResponse(ref('/api/responses'), ref(10), [], mockApi);

    await expect(save({ tops: [1] })).rejects.toThrow('Network error');

    expect(saving.value).toBe(false);
  });
});
