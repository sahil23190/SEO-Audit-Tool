"use client";

import { useEffect, useState } from "react";
import { Globe2, ShieldCheck } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Select } from "@/components/ui/select";
import {
  connectGsc, disconnectGsc, getGscProperties, selectGscProperty, type GscProperty, type GscStatus,
} from "@/lib/api-gsc";

export function SearchConsoleConnection({
  status, onPropertySelected, onDisconnected,
}: {
  status: GscStatus;
  onPropertySelected: () => void;
  onDisconnected: () => void;
}) {
  const [connecting, setConnecting] = useState(false);
  const [properties, setProperties] = useState<GscProperty[] | null>(null);
  const [selected, setSelected] = useState("");
  const [saving, setSaving] = useState(false);
  const [disconnecting, setDisconnecting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!status.connected) return;
    getGscProperties()
      .then((props) => {
        setProperties(props);
        if (props.length > 0) setSelected(props[0].site_url);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load properties"));
  }, [status.connected]);

  async function handleConnect() {
    setConnecting(true);
    setError(null);
    try {
      const { authorize_url } = await connectGsc();
      window.location.href = authorize_url;
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start connection");
      setConnecting(false);
    }
  }

  async function handleSaveProperty() {
    if (!selected) return;
    setSaving(true);
    setError(null);
    try {
      await selectGscProperty(selected);
      onPropertySelected();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save property");
    } finally {
      setSaving(false);
    }
  }

  async function handleDisconnect() {
    setDisconnecting(true);
    setError(null);
    try {
      await disconnectGsc();
      onDisconnected();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to disconnect");
      setDisconnecting(false);
    }
  }

  if (!status.connected) {
    return (
      <Card>
        <CardContent className="flex flex-col items-center gap-3 py-12 text-center">
          <div className="flex h-12 w-12 items-center justify-center rounded-full bg-primary/15 text-primary">
            <ShieldCheck className="h-6 w-6" />
          </div>
          <h2 className="text-lg font-bold">Connect Google Search Console</h2>
          <p className="max-w-md text-sm text-foreground/60">
            Keyword Research runs on your own Search Console data -- real queries, clicks, impressions, and rankings
            for your site, free and official. Connect your Google account to get started.
          </p>
          <Button onClick={handleConnect} disabled={connecting} className="mt-2">
            {connecting ? "Redirecting..." : "Connect Google Search Console"}
          </Button>
          {error && <p className="text-sm text-red-400">{error}</p>}
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardContent className="flex flex-col items-center gap-3 py-12 text-center">
        <div className="flex h-12 w-12 items-center justify-center rounded-full bg-primary/15 text-primary">
          <Globe2 className="h-6 w-6" />
        </div>
        <h2 className="text-lg font-bold">Choose a property</h2>
        <p className="max-w-md text-sm text-foreground/60">
          Search Console is connected. Pick which verified property to pull keyword data from.
        </p>

        {properties === null ? (
          <p className="text-sm text-foreground/50">Loading your properties...</p>
        ) : properties.length === 0 ? (
          <p className="text-sm text-foreground/50">
            No verified properties found on this Google account. Verify a site in Search Console first.
          </p>
        ) : (
          <div className="mt-2 flex w-full max-w-sm flex-col gap-3">
            <Select value={selected} onChange={(e) => setSelected(e.target.value)}>
              {properties.map((p) => <option key={p.site_url} value={p.site_url}>{p.site_url}</option>)}
            </Select>
            <Button onClick={handleSaveProperty} disabled={saving}>
              {saving ? "Saving..." : "Use this property"}
            </Button>
          </div>
        )}

        <Button variant="outline" size="sm" onClick={handleDisconnect} disabled={disconnecting} className="mt-1">
          {disconnecting ? "Disconnecting..." : "Disconnect Search Console"}
        </Button>

        {error && <p className="text-sm text-red-400">{error}</p>}
      </CardContent>
    </Card>
  );
}
