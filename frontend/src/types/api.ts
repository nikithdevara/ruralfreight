export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  pageSize: number;
}

export interface ApiError {
  code: string;
  message: string;
  statusCode: number;
  details?: Record<string, string>;
}

export interface ServiceResult<T> {
  data: T;
  source: 'mock' | 'api';
  generatedAt: string;
}
