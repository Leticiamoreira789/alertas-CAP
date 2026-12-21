export type PushState = "unsupported" | "ios-install" | "denied" | "off" | "on" | "unconfigured";

export const isIOS = () => /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
const standalone = () => window.matchMedia("(display-mode: standalone)").matches || (navigator as unknown as { standalone?: boolean }).standalone === true;

export function supportsPush() {
  return "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
}

export async function currentState(): Promise<PushState> {
  if (!supportsPush()) return isIOS() && !standalone() ? "ios-install" : "unsupported";
  if (Notification.permission === "denied") return "denied";
  const reg = await navigator.serviceWorker.getRegistration("/sw.js");
  const sub = await reg?.pushManager.getSubscription();
  return sub && Notification.permission === "granted" ? "on" : "off";
}

function b64ToBytes(b64: string): Uint8Array<ArrayBuffer> {
  const pad = "=".repeat((4 - (b64.length % 4)) % 4);
  const raw = atob((b64 + pad).replace(/-/g, "+").replace(/_/g, "/"));
  const out = new Uint8Array(new ArrayBuffer(raw.length));
  for (let i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i);
  return out;
}

export async function enablePush(geocode?: string): Promise<PushState> {
  if (!supportsPush()) return isIOS() ? "ios-install" : "unsupported";
  const perm = await Notification.requestPermission();
  if (perm !== "granted") return perm === "denied" ? "denied" : "off";
  const kr = await fetch("/api/push/public-key", { cache: "no-store" });
  if (kr.status === 503) return "unconfigured";
  if (!kr.ok) throw new Error(`Chave pública indisponível (${kr.status})`);
  const { publicKey } = await kr.json();
  const reg = await navigator.serviceWorker.register("/sw.js");
  await navigator.serviceWorker.ready;
  const sub =
    (await reg.pushManager.getSubscription()) ??
    (await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64ToBytes(publicKey) }));
  const r = await fetch("/api/push/subscribe", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...sub.toJSON(), geocode: geocode ?? null }),
  });
  if (!r.ok) throw new Error(`Falha ao registrar inscrição (${r.status})`);
  return "on";
}

export async function sendTest(): Promise<void> {
  const r = await fetch("/api/push/test", { method: "POST" });
  if (!r.ok) throw new Error(`Teste falhou (${r.status})`);
}
