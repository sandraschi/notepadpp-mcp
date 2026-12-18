import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  BookOpen,
  Braces,
  Cpu,
  FileCode,
  FileText,
  FolderTree,
  GitCompare,
  MonitorPlay,
  SpellCheck,
  Wrench,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiFetch, fetchEditor, fetchHealth } from "@/lib/api";

export function Dashboard() {
  const [health, setHealth] = useState<{
    ok?: boolean;
    service?: string;
    version?: string;
    mcp?: string;
  } | null>(null);
  const [toolCount, setToolCount] = useState<number | null>(null);
  const [statusUser, setStatusUser] = useState<string | null>(null);

  const editor = useQuery({
    queryKey: ["editor"],
    queryFn: fetchEditor,
    refetchInterval: 4000,
    retry: 1,
  });

  useEffect(() => {
    let cancelled = false;
    fetchHealth().then((h) => {
      if (!cancelled) setHealth(h);
    });
    apiFetch("/api/tools")
      .then((r) => (r.ok ? r.json() : { tools: [] }))
      .then((data: { tools?: unknown[] }) => {
        if (!cancelled)
          setToolCount(Array.isArray(data.tools) ? data.tools.length : null);
      })
      .catch(() => {
        if (!cancelled) setToolCount(null);
      });
    apiFetch("/api/status")
      .then((r) => (r.ok ? r.json() : null))
      .then((data: { user?: string } | null) => {
        if (!cancelled && data?.user) setStatusUser(data.user);
      })
      .catch(() => {
        if (!cancelled) setStatusUser(null);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const ed = editor.data;
  const connected = ed?.connected === true;
  const pluginCount =
    ed &&
    typeof ed.plugins_on_disk === "object" &&
    ed.plugins_on_disk !== null &&
    "count" in ed.plugins_on_disk
      ? Number((ed.plugins_on_disk as { count?: number }).count)
      : null;

  const jobs = [
    {
      title: "Markdown",
      text: "Rendered view, outline, and Marksman links",
      icon: BookOpen,
    },
    {
      title: "Rust",
      text: "rust-analyzer, plus cargo build and run",
      icon: FileCode,
    },
    {
      title: "Compare",
      text: "Dual pane, colors, next and previous diff",
      icon: GitCompare,
    },
    {
      title: "Spelling",
      text: "DSpellCheck on prose, comments, and strings",
      icon: SpellCheck,
    },
    {
      title: "Data files",
      text: "TOML, YAML, XML, and JSON",
      icon: Braces,
    },
    {
      title: "Files",
      text: "Folder tree and a hex view",
      icon: FolderTree,
    },
  ];

  return (
    <div className="space-y-6">
      <section className="relative overflow-hidden rounded-2xl border border-emerald-400/30 bg-[radial-gradient(ellipse_at_top_left,rgba(16,185,129,0.22),transparent_42%),linear-gradient(155deg,#020617_0%,#0f172a_58%,#022c22_100%)] p-6 shadow-lg shadow-black/40">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
          <div className="max-w-2xl">
            <p className="text-[11px] font-semibold uppercase tracking-[0.28em] text-emerald-300/80">
              Notepad++ bridge
            </p>
            <h2 className="mt-2 text-4xl font-semibold tracking-tight text-white">
              Notepad++ MCP
            </h2>
            <p className="mt-3 max-w-xl text-sm leading-relaxed text-slate-300">
              The editor stays Notepad++. This page is the live bridge: the open
              file, the tool count, and the plugins installed on this machine.
            </p>
            <div className="mt-4 flex flex-wrap items-center gap-2 text-xs">
              <span className="rounded-full border border-emerald-300/40 bg-emerald-400/10 px-3 py-1 font-medium text-emerald-100">
                {health?.version ? `v${health.version}` : "version pending"}
              </span>
              <span className="rounded-full border border-slate-600 bg-slate-950/50 px-3 py-1 text-slate-300">
                API 10815
              </span>
              <span className="rounded-full border border-slate-600 bg-slate-950/50 px-3 py-1 text-slate-300">
                UI 10814
              </span>
              <Link
                to="/editor"
                className="rounded-full border border-slate-600 px-3 py-1 text-emerald-300 hover:border-emerald-400/50"
              >
                Editor
              </Link>
              <Link
                to="/help"
                className="rounded-full border border-emerald-400/40 bg-emerald-400/10 px-3 py-1 text-emerald-100 hover:bg-emerald-400/20"
              >
                Plugin guide
              </Link>
            </div>
          </div>
          <div className="grid w-full grid-cols-3 gap-2 lg:max-w-md">
            <div className="rounded-xl border border-white/10 bg-slate-950/50 px-3 py-3">
              <p className="text-[10px] uppercase tracking-wider text-slate-500">
                Bridge
              </p>
              <p
                className={
                  health?.ok
                    ? "mt-1 text-lg font-semibold text-emerald-300"
                    : "mt-1 text-lg font-semibold text-amber-300"
                }
              >
                {health == null ? "..." : health.ok ? "Up" : "Down"}
              </p>
            </div>
            <div className="rounded-xl border border-white/10 bg-slate-950/50 px-3 py-3">
              <p className="text-[10px] uppercase tracking-wider text-slate-500">
                Editor
              </p>
              <p
                className={
                  connected
                    ? "mt-1 text-lg font-semibold text-emerald-300"
                    : "mt-1 text-lg font-semibold text-amber-300"
                }
              >
                {editor.isLoading ? "..." : connected ? "Live" : "Waiting"}
              </p>
            </div>
            <div className="rounded-xl border border-white/10 bg-slate-950/50 px-3 py-3">
              <p className="text-[10px] uppercase tracking-wider text-slate-500">
                Plugins
              </p>
              <p className="mt-1 text-lg font-semibold text-white">
                {pluginCount != null ? pluginCount : "..."}
              </p>
            </div>
          </div>
        </div>
        <div className="mt-6 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {jobs.map((job) => (
            <Link
              key={job.title}
              to="/help"
              className="group flex items-start gap-3 rounded-xl border border-white/10 bg-slate-950/40 px-3 py-3 hover:border-emerald-400/40 hover:bg-slate-950/70"
            >
              <job.icon className="mt-0.5 h-4 w-4 shrink-0 text-emerald-300" />
              <span>
                <span className="block text-sm font-medium text-white">
                  {job.title}
                </span>
                <span className="mt-0.5 block text-xs leading-relaxed text-slate-400 group-hover:text-slate-300">
                  {job.text}
                </span>
              </span>
            </Link>
          ))}
        </div>
      </section>

      {health?.ok !== true && (
        <Link
          to="/help"
          data-testid="onboarding-cue"
          className="block rounded-lg bg-red-600 px-4 py-3 text-center text-sm font-semibold text-white hover:bg-red-500"
        >
          Notepad++ bridge not connected. Complete onboarding (install Notepad++
          8+, start the backend) to go live
        </Link>
      )}

      <Card className="border-emerald-900/50 bg-slate-950/50 ring-1 ring-emerald-500/20">
        <CardHeader className="flex flex-row items-center gap-2 pb-2">
          <MonitorPlay className="h-5 w-5 text-emerald-400" />
          <CardTitle className="text-white">Running Notepad++</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          {editor.isLoading && (
            <p className="text-slate-400 text-sm">Loading editor snapshot…</p>
          )}
          {editor.isError && (
            <p className="text-red-400 text-sm">
              {(editor.error as Error).message}
            </p>
          )}
          {ed && (
            <>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4 text-sm">
                <div>
                  <p className="text-slate-500 text-xs uppercase tracking-wide">
                    Connection
                  </p>
                  <p
                    className={
                      connected
                        ? "text-emerald-400 font-semibold"
                        : "text-amber-400 font-semibold"
                    }
                  >
                    {connected ? "Connected" : "Not connected"}
                  </p>
                  {!connected && "reason" in ed && (
                    <p className="text-xs text-slate-500 mt-1">
                      {String(ed.reason)}
                    </p>
                  )}
                </div>
                <div>
                  <p className="text-slate-500 text-xs uppercase tracking-wide">
                    PID
                  </p>
                  <p className="text-slate-100 font-mono">
                    {ed.pid != null ? String(ed.pid) : "-"}
                  </p>
                </div>
                <div>
                  <p className="text-slate-500 text-xs uppercase tracking-wide">
                    Modified (title hint)
                  </p>
                  <p className="text-slate-100">
                    {ed.is_modified_hint === true ? "Yes (*)" : "No"}
                  </p>
                </div>
                <div>
                  <p className="text-slate-500 text-xs uppercase tracking-wide">
                    Plugins (DLLs on disk)
                  </p>
                  <p className="text-slate-100">
                    {pluginCount != null ? pluginCount : "-"}
                  </p>
                </div>
              </div>
              <div>
                <p className="text-slate-500 text-xs uppercase tracking-wide mb-1">
                  Window title
                </p>
                <p className="text-slate-200 font-mono text-sm break-all">
                  {String(ed.window_title ?? "-")}
                </p>
              </div>
              <div>
                <p className="text-slate-500 text-xs uppercase tracking-wide mb-1">
                  Active file (from title)
                </p>
                <p className="text-slate-100 text-sm break-all">
                  {String(ed.active_file_hint ?? "-")}
                </p>
              </div>
              <div>
                <p className="text-slate-500 text-xs uppercase tracking-wide mb-1">
                  Display name
                </p>
                <p className="text-slate-100 text-sm break-all">
                  {String(
                    ed.active_file_display_name ?? ed.active_file_hint ?? "-",
                  )}
                </p>
              </div>
              <div>
                <p className="text-slate-500 text-xs uppercase tracking-wide mb-1">
                  Resolved path (disk)
                </p>
                <p className="text-emerald-400/90 font-mono text-xs break-all">
                  {ed.resolved_path != null ? String(ed.resolved_path) : "-"}
                </p>
              </div>
              {ed.file_stats &&
                typeof ed.file_stats === "object" &&
                ed.file_stats !== null && (
                  <div className="rounded-md border border-slate-800 bg-slate-900/40 p-3 space-y-2">
                    <p className="text-slate-500 text-xs uppercase tracking-wide">
                      On-disk stats (active file)
                    </p>
                    <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4 text-sm">
                      <div>
                        <span className="text-slate-500 text-xs">Size</span>
                        <p className="text-slate-100 font-mono">
                          {"size_bytes" in ed.file_stats &&
                          ed.file_stats.size_bytes != null
                            ? String(ed.file_stats.size_bytes)
                            : "-"}{" "}
                          bytes
                        </p>
                      </div>
                      <div>
                        <span className="text-slate-500 text-xs">Lines</span>
                        <p className="text-slate-100 font-mono">
                          {"line_count" in ed.file_stats &&
                          ed.file_stats.line_count != null
                            ? String(ed.file_stats.line_count)
                            : String(
                                (ed.file_stats as { line_count_note?: string })
                                  .line_count_note ?? "-",
                              )}
                        </p>
                      </div>
                      <div>
                        <span className="text-slate-500 text-xs">
                          Extension
                        </span>
                        <p className="text-slate-100 font-mono">
                          {String(
                            (ed.file_stats as { extension?: string })
                              .extension ?? "-",
                          )}
                        </p>
                      </div>
                      <div>
                        <span className="text-slate-500 text-xs">
                          Modified (UTC)
                        </span>
                        <p className="text-slate-100 font-mono text-xs break-all">
                          {String(
                            (ed.file_stats as { modified_utc?: string })
                              .modified_utc ?? "-",
                          )}
                        </p>
                      </div>
                    </div>
                  </div>
                )}
              <div>
                <p className="text-slate-500 text-xs uppercase tracking-wide mb-1">
                  Executable
                </p>
                <p className="text-slate-400 font-mono text-xs break-all">
                  {String(ed.executable ?? "-")}
                </p>
              </div>
              {ed.tab_ops && typeof ed.tab_ops === "object" && (
                <details className="text-xs">
                  <summary className="cursor-pointer text-slate-400 hover:text-slate-200">
                    tab_ops list payload
                  </summary>
                  <pre className="mt-2 p-3 rounded-md bg-slate-900/80 text-slate-300 overflow-x-auto whitespace-pre-wrap border border-slate-800">
                    {JSON.stringify(ed.tab_ops, null, 2)}
                  </pre>
                </details>
              )}
            </>
          )}
        </CardContent>
      </Card>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Card className="border-slate-800 bg-slate-950/50">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-slate-200">
              MCP tools
            </CardTitle>
            <Wrench className="h-4 w-4 text-emerald-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-white">
              {toolCount ?? "-"}
            </div>
            <p className="text-xs text-slate-400">from GET /api/tools</p>
          </CardContent>
        </Card>

        <Card className="border-slate-800 bg-slate-950/50">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-slate-200">
              Bridge
            </CardTitle>
            <Activity className="h-4 w-4 text-blue-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-white">
              {health?.ok ? "Up" : "Down"}
            </div>
            <p className="text-xs text-slate-400">GET /api/health</p>
          </CardContent>
        </Card>

        <Card className="border-slate-800 bg-slate-950/50">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-slate-200">
              Service
            </CardTitle>
            <Cpu className="h-4 w-4 text-purple-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-white truncate">
              {health?.service ?? "-"}
            </div>
            <p className="text-xs text-slate-400 truncate">
              {health?.mcp ?? ""}
            </p>
          </CardContent>
        </Card>

        <Card className="border-slate-800 bg-slate-950/50">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-slate-200">
              Dashboard user
            </CardTitle>
            <FileText className="h-4 w-4 text-orange-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-white">
              {statusUser ?? "-"}
            </div>
            <p className="text-xs text-slate-400">
              GET /api/status (Basic auth)
            </p>
          </CardContent>
        </Card>
      </div>

      <details className="rounded-xl border border-slate-800 bg-slate-950/40 px-4 py-3">
        <summary className="cursor-pointer text-sm text-slate-300">
          Bridge snapshot
        </summary>
        <pre className="mt-3 font-mono text-xs p-4 overflow-x-auto border border-slate-800 rounded-md bg-slate-900/50 text-slate-300 whitespace-pre-wrap">
          {JSON.stringify(
            { health, toolCount, statusUser, editor: ed ?? editor.error },
            null,
            2,
          )}
        </pre>
      </details>
    </div>
  );
}
