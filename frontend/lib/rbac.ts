import type { Role } from "./types";

export const ALL_ROLES: Role[] = [
  "Administrator",
  "Clinical Reviewer",
  "Interoperability Operator",
  "Auditor",
];

export const ROLE_ROUTES: Record<Role, readonly string[]> = {
  Administrator: [
    "/overview",
    "/ingestion",
    "/terminology",
    "/patients",
    "/resolution",
    "/review",
    "/fhir/transformation",
    "/fhir/validation",
    "/fhir/exchange",
    "/hospitals",
    "/analytics",
    "/audit",
    "/security",
    "/settings",
    "/about",
    "/documentation",
  ],
  "Clinical Reviewer": [
    "/overview",
    "/terminology",
    "/patients",
    "/resolution",
    "/review",
    "/about",
    "/documentation",
  ],
  "Interoperability Operator": [
    "/overview",
    "/ingestion",
    "/terminology",
    "/patients",
    "/fhir/transformation",
    "/fhir/validation",
    "/fhir/exchange",
    "/hospitals",
    "/about",
    "/documentation",
  ],
  Auditor: [
    "/overview",
    "/patients",
    "/analytics",
    "/audit",
    "/security",
    "/about",
    "/documentation",
  ],
};

export const ROLE_DESCRIPTIONS: Record<Role, string> = {
  Administrator: "Full access to configuration, audit logs, security controls, ingestion, and clinical review.",
  "Clinical Reviewer": "Reviews uncertain AI patient matches, approves terminology mappings, and inspects patient records.",
  "Interoperability Operator": "Manages hospital data ingestion, FHIR transformation, validation, and exchange workflows.",
  Auditor: "Read-only oversight of tamper-evident audit logs, security events, analytics, and masked patient records.",
};

export function canAccessRoute(role: Role | undefined | null, pathname: string): boolean {
  if (!role) return false;
  const allowed = ROLE_ROUTES[role] ?? [];
  return allowed.some((route) => pathname === route || pathname.startsWith(`${route}/`));
}

export function requiredRolesForRoute(pathname: string): Role[] {
  return ALL_ROLES.filter((role) => canAccessRoute(role, pathname));
}
