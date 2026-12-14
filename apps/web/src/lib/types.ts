// Types come from the generated OpenAPI contract. Never hand-write API types (CLAUDE.md rule 3).
import type { components } from "@contract/types";

type S = components["schemas"];
export type DocumentSummary = S["DocumentSummary"];
export type DocumentResult = S["DocumentResult"];
export type ExtractedField = S["ExtractedField"];
export type LineItem = S["LineItem"];
export type Candidate = S["Candidate"];
export type ValidatorResult = S["ValidatorResult"];
export type RecoveryHistory = S["RecoveryHistory"];
export type HistoryExport = S["HistoryExport"];
export type DeleteAllResult = S["DeleteAllResult"];
export type RecoveryAttempt = S["RecoveryAttempt"];
export type ProcessingEvent = S["ProcessingEvent"];
export type OverviewMetrics = S["OverviewMetrics"];
export type ReviewItem = S["ReviewItem"];
export type ReviewEvent = S["ReviewEvent"];
export type ReportRow = S["ReportRow"];
export type Job = S["Job"];
export type InjectedFault = S["InjectedFault"];
export type DemoFaultRequest = S["DemoFaultRequest"];
export type FieldStatus = ExtractedField["status"];
export type DocumentStatus = DocumentSummary["status"];
export type Stage = NonNullable<ProcessingEvent["stage"]>;
export type StageState = NonNullable<ProcessingEvent["state"]>;
export type ReviewDecision = S["ReviewDecisionRequest"]["decision"];
export type Bbox = [number, number, number, number];
