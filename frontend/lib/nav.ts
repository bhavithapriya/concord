import { Home, Inbox, Users, GitMerge, ClipboardList, Tag, Shuffle, ShieldCheck, ArrowLeftRight, Building2, BarChart3, Shield, Lock, Settings, BookOpen, type LucideIcon } from "lucide-react";
export interface NavItem { href: string; label: string; icon: LucideIcon }
export const NAV: { title?: string; items: NavItem[] }[] = [
  { items: [
    { href: "/overview", label: "Overview", icon: Home }, { href: "/ingestion", label: "Data Ingestion", icon: Inbox },
    { href: "/terminology", label: "Terminology Mapping", icon: Tag }, { href: "/patients", label: "Patients", icon: Users },
    { href: "/resolution", label: "Identity Resolution", icon: GitMerge }, { href: "/review", label: "Review Queue", icon: ClipboardList } ] },
  { title: "FHIR & Exchange", items: [
    { href: "/fhir/transformation", label: "Transformation", icon: Shuffle }, { href: "/fhir/validation", label: "Validation", icon: ShieldCheck },
    { href: "/fhir/exchange", label: "API Exchange", icon: ArrowLeftRight } ] },
  { items: [
    { href: "/hospitals", label: "Hospitals", icon: Building2 }, { href: "/analytics", label: "Analytics", icon: BarChart3 },
    { href: "/audit", label: "Audit & Privacy", icon: Shield }, { href: "/security", label: "Security Center", icon: Lock } ] },
  { items: [{ href: "/settings", label: "Settings", icon: Settings }, { href: "/about", label: "About", icon: BookOpen }] },
];
