// Typed API client with retry logic and exponential backoff

interface ApiConfig {
  baseUrl: string;
  timeout: number;
  retries: number;
  retryDelay: number;
}

interface RetryConfig {
  attempts: number;
  delay: number;
  maxDelay: number;
  factor: number;
}

class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
    public response?: any
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

export class ApiClient {
  private config: ApiConfig;
  private retryConfig: RetryConfig;

  constructor(config: Partial<ApiConfig> = {}) {
    this.config = {
      baseUrl: '',
      timeout: 10000,
      retries: 3,
      retryDelay: 1000,
      ...config
    };
    
    this.retryConfig = {
      attempts: 0,
      delay: this.config.retryDelay,
      maxDelay: 30000,
      factor: 2
    };
  }

  private async sleep(ms: number): Promise<void> {
    return new Promise(resolve => setTimeout(resolve, ms));
  }

  private async fetchWithTimeout(
    url: string,
    options: RequestInit = {}
  ): Promise<Response> {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), this.config.timeout);

    try {
      const response = await fetch(url, {
        ...options,
        signal: controller.signal,
        headers: {
          'Content-Type': 'application/json',
          ...options.headers
        }
      });
      clearTimeout(timeoutId);
      return response;
    } catch (error) {
      clearTimeout(timeoutId);
      throw error;
    }
  }

  private async retryableRequest<T>(
    url: string,
    options: RequestInit = {}
  ): Promise<T> {
    let lastError: Error;
    let delay = this.config.retryDelay;

    for (let attempt = 0; attempt <= this.config.retries; attempt++) {
      try {
        const response = await this.fetchWithTimeout(url, options);
        
        if (!response.ok) {
          throw new ApiError(
            `HTTP ${response.status}: ${response.statusText}`,
            response.status,
            await response.text().catch(() => null)
          );
        }

        const data = await response.json();
        return data;
      } catch (error) {
        lastError = error as Error;
        
        // Don't retry on client errors (4xx)
        if (error instanceof ApiError && error.status >= 400 && error.status < 500) {
          throw error;
        }

        // Don't retry on last attempt
        if (attempt === this.config.retries) {
          break;
        }

        // Exponential backoff with jitter
        const jitter = Math.random() * 0.1 * delay;
        await this.sleep(delay + jitter);
        delay = Math.min(delay * this.retryConfig.factor, this.retryConfig.maxDelay);
      }
    }

    throw lastError!;
  }

  async get<T>(endpoint: string): Promise<T> {
    const url = `${this.config.baseUrl}${endpoint}`;
    return this.retryableRequest<T>(url, { method: 'GET' });
  }

  async post<T>(endpoint: string, data?: any): Promise<T> {
    const url = `${this.config.baseUrl}${endpoint}`;
    return this.retryableRequest<T>(url, {
      method: 'POST',
      body: data ? JSON.stringify(data) : undefined
    });
  }

  async put<T>(endpoint: string, data?: any): Promise<T> {
    const url = `${this.config.baseUrl}${endpoint}`;
    return this.retryableRequest<T>(url, {
      method: 'PUT',
      body: data ? JSON.stringify(data) : undefined
    });
  }

  async delete<T>(endpoint: string): Promise<T> {
    const url = `${this.config.baseUrl}${endpoint}`;
    return this.retryableRequest<T>(url, { method: 'DELETE' });
  }
}

// Health check with exponential backoff
export class HealthChecker {
  private isHealthy = true;
  private currentDelay = 3000; // Start with 3s
  private maxDelay = 30000; // Max 30s
  private factor = 2;
  private timeoutId: NodeJS.Timeout | null = null;

  constructor(
    private api: ApiClient,
    private onHealthChange: (isHealthy: boolean) => void
  ) {}

  start(): void {
    this.check();
  }

  stop(): void {
    if (this.timeoutId) {
      clearTimeout(this.timeoutId);
      this.timeoutId = null;
    }
  }

  private async check(): Promise<void> {
    try {
      await this.api.get<{ ok: boolean }>('/api/health');
      
      if (!this.isHealthy) {
        this.isHealthy = true;
        this.currentDelay = 3000; // Reset delay on recovery
        this.onHealthChange(true);
      }
      
      this.scheduleNext(3000); // Normal 3s interval when healthy
    } catch (error) {
      if (this.isHealthy) {
        this.isHealthy = false;
        this.onHealthChange(false);
      }
      
      // Exponential backoff on errors
      this.scheduleNext(this.currentDelay);
      this.currentDelay = Math.min(this.currentDelay * this.factor, this.maxDelay);
    }
  }

  private scheduleNext(delay: number): void {
    this.timeoutId = setTimeout(() => this.check(), delay);
  }
}

// API type definitions
export interface HealthResponse {
  ok: boolean;
  version: string;
  uptime_s: number;
}

export interface Agent {
  id: string;
  name: string;
  caps: string[];
}

export interface Run {
  run_id: string;
  agent_id: string;
  status: 'QUEUED' | 'RUNNING' | 'SUCCESS' | 'ERROR' | 'STEP';
  ts: string;
  progress?: number;
  checkpoint_id?: string;
}

export interface RunDetail extends Run {
  prompt?: string;
  error?: string;
}

export interface Step {
  idx: number;
  kind: 'plan' | 'tool' | 'call';
  name: string;
  ok: boolean;
  latency_ms: number;
  ts?: string;
}

export interface LogsResponse {
  lines: string[];
  next_offset: number;
}

export interface CheckpointResponse {
  checkpoint_id: string;
}

export interface ReportResponse {
  url: string;
}

// Create default API client
export const api = new ApiClient();