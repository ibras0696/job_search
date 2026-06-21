// Mirrors backend src/common/schemas.py - ApiResponse[T] = {ok, data, error, meta}.

export interface ApiError {
  code: string;
  message: string;
}

export interface ApiResponse<T> {
  ok: boolean;
  data: T | null;
  error: ApiError | null;
  meta: Record<string, unknown> | null;
}
