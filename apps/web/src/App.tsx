import { useEffect, useState } from "react";

interface PlatformInfo {
  name: string;
  core_api_version: string;
  service_version: string;
  environment: string;
}

type ApiState =
  | { status: "loading" }
  | { status: "online"; info: PlatformInfo }
  | { status: "offline" };

/**
 * Phase 1 shell placeholder. The full application shell (auth, organization
 * context, module navigation from manifests, map workspace, jobs monitor)
 * arrives in Phase 5 — see docs/architecture/implementation-checklist.md.
 */
export function App() {
  const [api, setApi] = useState<ApiState>({ status: "loading" });

  useEffect(() => {
    let cancelled = false;
    fetch("/api/v1")
      .then((response) => {
        if (!response.ok) throw new Error(`API returned ${response.status}`);
        return response.json() as Promise<PlatformInfo>;
      })
      .then((info) => {
        if (!cancelled) setApi({ status: "online", info });
      })
      .catch(() => {
        if (!cancelled) setApi({ status: "offline" });
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <main className="shell">
      <header>
        <h1>Open Roots</h1>
        <p>Open platform for regenerative agriculture, land restoration, and rural operations.</p>
      </header>

      <section aria-live="polite" className="status-card">
        <h2>Platform status</h2>
        {api.status === "loading" && <p>Checking core API…</p>}
        {api.status === "offline" && (
          <p role="alert">
            Core API unreachable. Start it with <code>make dev</code>.
          </p>
        )}
        {api.status === "online" && (
          <dl>
            <dt>Core API version</dt>
            <dd>{api.info.core_api_version}</dd>
            <dt>Service version</dt>
            <dd>{api.info.service_version}</dd>
            <dt>Environment</dt>
            <dd>{api.info.environment}</dd>
          </dl>
        )}
      </section>

      <section className="status-card">
        <h2>Modules</h2>
        <p>
          Module navigation is generated from enabled module manifests once the module registry
          lands (Phase 3) and the shell is built out (Phase 5).
        </p>
      </section>
    </main>
  );
}
