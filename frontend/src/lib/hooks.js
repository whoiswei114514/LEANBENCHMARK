import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "./api.js";

export function useResource(path, pollMs = 15000) {
  const [state, setState] = useState({ path, data: null, error: "", loading: Boolean(path), refreshing: false });
  const [revision, setRevision] = useState(0);
  const refresh = useCallback(() => setRevision((value) => value + 1), []);
  const setData = useCallback((data) => setState({ path, data, error: "", loading: false, refreshing: false }), [path]);
  const version = useRef(0);

  useEffect(() => {
    window.addEventListener("leanbenchmark:credentials-changed", refresh);
    return () => window.removeEventListener("leanbenchmark:credentials-changed", refresh);
  }, [refresh]);

  useEffect(() => {
    if (!path) return;
    const current = ++version.current;
    const controller = new AbortController();
    let pending = false;
    async function load() {
      if (pending || controller.signal.aborted) return;
      pending = true;
      setState((old) => ({
        ...old, path,
        data: old.path === path ? old.data : null,
        loading: old.path !== path || old.data === null,
        refreshing: old.path === path && old.data !== null,
      }));
      try {
        const data = await api(path, { signal: controller.signal });
        if (current === version.current && !controller.signal.aborted) {
          setState({ path, data, error: "", loading: false, refreshing: false });
        }
      } catch (error) {
        if (error.name !== "AbortError" && current === version.current && !controller.signal.aborted) {
          setState((old) => ({ ...old, error: error.message, loading: false, refreshing: false }));
        }
      } finally {
        pending = false;
      }
    }
    load();
    const timer = pollMs ? setInterval(() => {
      if (document.visibilityState === "visible") load();
    }, pollMs) : null;
    return () => {
      controller.abort();
      if (timer) clearInterval(timer);
    };
  }, [path, pollMs, revision]);

  return {
    ...(state.path === path ? state : { data: null, error: "", loading: Boolean(path), refreshing: false }),
    refresh,
    setData,
  };
}

export function useRoute() {
  const getRoute = () => window.location.hash.replace(/^#/, "") || "/";
  const [route, setRoute] = useState(getRoute);
  useEffect(() => {
    const onChange = () => {
      setRoute(getRoute());
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);
  return route.split("?")[0].split("/").filter(Boolean);
}

export function navigate(path) {
  window.location.hash = path;
}
