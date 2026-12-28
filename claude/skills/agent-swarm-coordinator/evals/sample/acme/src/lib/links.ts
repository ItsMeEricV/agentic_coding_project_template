export function pageLink(path: string) {
  return new URL(path, 'https://acme.example.com').toString();
}
