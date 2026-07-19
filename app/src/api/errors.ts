import axios from "axios";
import type { ApiErrorBody } from "@/types/api";

export interface FriendlyError {
  title: string;
  description: string;
  technicalDetails?: string;
}

const CODE_MESSAGES: Record<string, { title: string; description: string }> = {
  PIPELINE_RUNNING: {
    title: "A pipeline is already running",
    description: "Wait for the current execution to finish before starting another.",
  },
  PIPELINE_FAILED: {
    title: "Pipeline execution failed",
    description: "The last run did not complete successfully. Check the logs for details.",
  },
  COOLDOWN_ACTIVE: {
    title: "Please wait before running again",
    description: "This demo shares a rate-limited API key — runs are briefly throttled to protect it. Try again shortly.",
  },
  INVALID_CONFIGURATION: {
    title: "Invalid configuration",
    description: "One or more settings are out of range. Correct the highlighted fields and try again.",
  },
  BACKEND_OFFLINE: {
    title: "Backend unavailable",
    description: "The application can't reach the API right now.",
  },
  FILE_NOT_FOUND: {
    title: "File not found",
    description: "The requested file isn't available on the server.",
  },
  TIMEOUT: {
    title: "Request timed out",
    description: "The server took too long to respond. Please retry.",
  },
  UNKNOWN_ERROR: {
    title: "Something went wrong",
    description: "An unexpected error occurred. Please retry.",
  },
};

/** Extracts the backend's {code, message, details} body from an Axios error, if present. */
export function getErrorEnvelope(error: unknown): ApiErrorBody | null {
  if (!axios.isAxiosError(error)) return null;
  const body = error.response?.data as { error?: ApiErrorBody } | undefined;
  return body?.error ?? null;
}

/** Maps any thrown error to a user-friendly {title, description}, never a raw stack trace (07.md §30). */
export function getFriendlyError(error: unknown): FriendlyError {
  const envelope = getErrorEnvelope(error);
  const technicalDetails =
    envelope?.message ?? (error instanceof Error ? error.message : undefined);

  if (envelope?.code && CODE_MESSAGES[envelope.code]) {
    return { ...CODE_MESSAGES[envelope.code], technicalDetails };
  }

  if (axios.isAxiosError(error)) {
    if (error.code === "ECONNABORTED") {
      return { ...CODE_MESSAGES.TIMEOUT, technicalDetails };
    }
    if (!error.response) {
      return { ...CODE_MESSAGES.BACKEND_OFFLINE, technicalDetails };
    }
  }

  return { ...CODE_MESSAGES.UNKNOWN_ERROR, technicalDetails };
}
