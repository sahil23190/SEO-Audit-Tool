"use client";

import { useState } from "react";
import { Search as SearchIcon } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";

const COUNTRIES = [
  { code: "", label: "All countries" },
  { code: "usa", label: "United States" },
  { code: "gbr", label: "United Kingdom" },
  { code: "can", label: "Canada" },
  { code: "aus", label: "Australia" },
  { code: "ind", label: "India" },
  { code: "deu", label: "Germany" },
  { code: "fra", label: "France" },
  { code: "esp", label: "Spain" },
  { code: "bra", label: "Brazil" },
  { code: "mex", label: "Mexico" },
  { code: "jpn", label: "Japan" },
];

const LANGUAGES = ["English", "Spanish", "French", "German", "Portuguese"];

export function KeywordSearch({
  onSearch, loading,
}: {
  onSearch: (keyword: string, country: string) => void;
  loading: boolean;
}) {
  const [keyword, setKeyword] = useState("");
  const [country, setCountry] = useState("");

  function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (!keyword.trim()) return;
    onSearch(keyword.trim(), country);
  }

  return (
    <Card>
      <CardContent className="pt-6">
        <form onSubmit={handleSubmit} className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <div className="flex-1">
            <label htmlFor="keyword-search-input" className="mb-1.5 block text-xs font-medium text-foreground/60">
              Keyword
            </label>
            <Input
              id="keyword-search-input"
              value={keyword}
              onChange={(e) => setKeyword(e.target.value)}
              placeholder="e.g. best running shoes"
              required
            />
          </div>
          <div className="sm:w-48">
            <label htmlFor="keyword-search-country" className="mb-1.5 block text-xs font-medium text-foreground/60">
              Country
            </label>
            <Select id="keyword-search-country" value={country} onChange={(e) => setCountry(e.target.value)}>
              {COUNTRIES.map((c) => <option key={c.code} value={c.code}>{c.label}</option>)}
            </Select>
          </div>
          <div className="sm:w-44">
            <label htmlFor="keyword-search-language" className="mb-1.5 flex items-center gap-1 text-xs font-medium text-foreground/60">
              Language
              <span className="text-foreground/35" title="Matched automatically to your selected country for search volume lookups -- Search Console itself doesn't report a language dimension.">
                (auto)
              </span>
            </label>
            <Select
              id="keyword-search-language"
              disabled
              defaultValue="English"
              aria-label="Language (matched automatically to your selected country)"
              title="Automatically matched to your selected country."
            >
              {LANGUAGES.map((l) => <option key={l}>{l}</option>)}
            </Select>
          </div>
          <Button type="submit" disabled={loading} className="gap-2 sm:w-auto">
            <SearchIcon className="h-4 w-4" />
            {loading ? "Searching..." : "Search"}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
