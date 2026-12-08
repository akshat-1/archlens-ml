/**
 * The local ArchLens server refuses state-changing requests that lack this header: a browser
 * can't add it to a request from another web site without a CORS preflight, which the server
 * never approves. So only the dashboard itself can edit files or start jobs.
 */
export function installLocalFetch(): void {
  const real = window.fetch.bind(window);
  window.fetch = (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
    const method = (init?.method ?? (input instanceof Request ? input.method : "GET")).toUpperCase();
    if (method === "GET" || method === "HEAD") return real(input, init);
    const headers = new Headers(init?.headers ?? (input instanceof Request ? input.headers : undefined));
    headers.set("X-ArchLens", "1");
    return real(input, { ...init, headers });
  };
}
