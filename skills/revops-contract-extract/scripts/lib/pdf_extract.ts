/**
 * Run the PDF read in a worker thread with a memory cap and a per-page deadline. The deadline is enforced by
 * terminating the thread, so it also stops a synchronous loop inside pdf.js.
 */
import { Worker } from "node:worker_threads";
import { PdfReadError } from "./pdf_read.ts";
import type { RawPdf, ReadLimits } from "./pdf_read.ts";

export interface ExtractOptions extends ReadLimits {
  pageTimeoutMs: number;
  maxHeapMb: number;
}

export function extractPdf(data: Uint8Array, options: ExtractOptions): Promise<RawPdf> {
  return new Promise((resolve, reject) => {
    const worker = new Worker(new URL("./pdf_worker.ts", import.meta.url), {
      workerData: { data, limits: { maxPages: options.maxPages, boldDetection: options.boldDetection }, denyNetwork: true },
      resourceLimits: { maxOldGenerationSizeMb: options.maxHeapMb },
      stdout: true,
      stderr: true,
    });
    let settled = false;
    let stage = "opening the file";
    let timer: NodeJS.Timeout | null = null;
    const finish = (error: Error | null, result?: RawPdf): void => {
      if (settled) return;
      settled = true;
      if (timer !== null) clearTimeout(timer);
      void worker.terminate();
      if (error !== null) reject(error);
      else resolve(result as RawPdf);
    };
    const arm = (): void => {
      if (timer !== null) clearTimeout(timer);
      timer = setTimeout(() => finish(new PdfReadError("failed", `timed out after ${options.pageTimeoutMs} ms while ${stage} (raise --page-timeout-ms for very large pages)`)), options.pageTimeoutMs);
    };
    arm();
    worker.on("message", (message: { type: string; n?: number; result?: RawPdf; kind?: string; message?: string }) => {
      if (message.type === "page") {
        stage = `reading page ${message.n ?? "?"}`;
        arm();
      } else if (message.type === "done") finish(null, message.result);
      else if (message.type === "error") {
        const kind = (message.kind ?? "failed") as "encrypted" | "invalid" | "too_many_pages" | "failed";
        finish(new PdfReadError(kind, message.message ?? "could not read the PDF"));
      }
    });
    worker.on("error", (error: Error & { code?: string }) => {
      if (error.code === "ERR_WORKER_OUT_OF_MEMORY") finish(new PdfReadError("failed", `ran out of memory (limit ${options.maxHeapMb} MB) while ${stage}`));
      else finish(new PdfReadError("failed", `could not read the PDF: ${error.message}`));
    });
    worker.on("exit", (code) => finish(new PdfReadError("failed", `the PDF reader stopped unexpectedly (exit ${code}) while ${stage}`)));
  });
}
