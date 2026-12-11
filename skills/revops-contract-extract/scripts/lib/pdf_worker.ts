/** Worker-thread entry: reads one PDF and posts progress per page, then the result or a typed error. */
import { parentPort, workerData } from "node:worker_threads";
import { PdfReadError, readPdf } from "./pdf_read.ts";
import type { ReadLimits } from "./pdf_read.ts";

interface Input {
  data: Uint8Array;
  limits: ReadLimits;
  denyNetwork: boolean;
}

const port = parentPort;
if (port === null) throw new Error("pdf_worker.ts must run as a worker thread");

const input = workerData as Input;
let networkAttempts = 0;
if (input.denyNetwork) {
  // Belt and braces: input is bytes and no URL option is passed, so pdf.js has nothing to fetch. Any attempt
  // is refused and counted, and the count is reported with the result.
  const refuse = (): Promise<never> => {
    networkAttempts += 1;
    return Promise.reject(new Error("network access is disabled in revops-contract-extract"));
  };
  const g = globalThis as Record<string, unknown>;
  g["fetch"] = refuse;
  g["XMLHttpRequest"] = class {
    constructor() {
      networkAttempts += 1;
      throw new Error("network access is disabled in revops-contract-extract");
    }
  };
}

const fail = (kind: string, message: string): void => port.postMessage({ type: "error", kind, message });
process.on("unhandledRejection", (reason) => fail("failed", `pdf.js error: ${(reason as Error)?.message ?? String(reason)}`));

readPdf(input.data, input.limits, (n) => port.postMessage({ type: "page", n }))
  .then((result) => port.postMessage({ type: "done", result: { ...result, network_attempts: networkAttempts } }))
  .catch((error: unknown) => {
    if (error instanceof PdfReadError) fail(error.kind, error.message);
    else fail("failed", `could not read the PDF: ${(error as Error)?.message ?? String(error)}`);
  });
