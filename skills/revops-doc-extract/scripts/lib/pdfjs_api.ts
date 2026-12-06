/**
 * Types for the small part of the vendored pdf.js (5.6.205) this skill calls. pdf.js ships as plain
 * JavaScript; these declarations cover only what `pdf_read.ts` uses. Type-only module: erased at run time.
 */

export interface PdfTextItem {
  str: string;
  /** [a, b, c, d, e, f]; e is x and f is y of the baseline, in PDF points from the bottom-left. */
  transform: number[];
  width: number;
  height: number;
  fontName: string;
  hasEOL?: boolean;
}

export interface PdfTextContent {
  items: Array<PdfTextItem | { type: string }>;
  styles: Record<string, { fontFamily?: string }>;
}

export interface PdfViewport {
  width: number;
  height: number;
}

export interface PdfOperatorList {
  fnArray: number[];
}

export interface PdfFontObject {
  name?: string;
  bold?: boolean;
  black?: boolean;
}

export interface PdfObjects {
  has(id: string): boolean;
  get(id: string): unknown;
}

export interface PdfPageProxy {
  getViewport(options: { scale: number }): PdfViewport;
  getTextContent(): Promise<PdfTextContent>;
  getOperatorList(): Promise<PdfOperatorList>;
  commonObjs: PdfObjects;
  cleanup(): void;
}

export interface PdfOutlineNode {
  title: string;
  dest: string | unknown[] | null;
  items: PdfOutlineNode[];
}

export interface PdfDocumentProxy {
  numPages: number;
  getPage(pageNumber: number): Promise<PdfPageProxy>;
  getOutline(): Promise<PdfOutlineNode[] | null>;
  getDestination(id: string): Promise<unknown[] | null>;
  getMetadata(): Promise<{ info?: Record<string, unknown> }>;
  destroy(): Promise<void>;
}

export interface PdfLoadingTask {
  promise: Promise<PdfDocumentProxy>;
  destroy(): Promise<void>;
}

export interface PdfDocumentParams {
  data: Uint8Array;
  isEvalSupported: boolean;
  disableFontFace: boolean;
  fontExtraProperties: boolean;
  useSystemFonts: boolean;
  useWorkerFetch: boolean;
  disableAutoFetch: boolean;
  disableStream: boolean;
  isOffscreenCanvasSupported: boolean;
  isImageDecoderSupported: boolean;
  stopAtErrors: boolean;
  verbosity: number;
}

export interface PdfjsModule {
  getDocument(params: PdfDocumentParams): PdfLoadingTask;
  GlobalWorkerOptions: { workerSrc: string };
  OPS: Record<string, number>;
}
