export function getApiUrl(path: string): string {
  const baseUrl = process.env.NEXT_PUBLIC_API_URL || "";
  if (baseUrl) {
    return `${baseUrl}${path}`;
  }
  return path;
}
