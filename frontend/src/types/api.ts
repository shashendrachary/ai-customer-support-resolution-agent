export type ApiResponse<TData> = {
  data: TData;
  requestId?: string;
};

export type ApiErrorResponse = {
  error: {
    code: string;
    message: string;
    requestId?: string;
    details?: unknown;
  };
};
