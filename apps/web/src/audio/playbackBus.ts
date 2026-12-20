/** Cross-feature playback mutex (studio vs listen). */

type Handler = () => void;

const studioPauseHandlers = new Set<Handler>();
const listenPauseHandlers = new Set<Handler>();
let studioTransportActive = false;

export function onStudioShouldPause(h: Handler): () => void {
  studioPauseHandlers.add(h);
  return () => studioPauseHandlers.delete(h);
}

export function onListenShouldPause(h: Handler): () => void {
  listenPauseHandlers.add(h);
  return () => listenPauseHandlers.delete(h);
}

/** Call when listen player starts — studio must pause. */
export function notifyListenStarted(): void {
  studioTransportActive = false;
  studioPauseHandlers.forEach((h) => {
    try {
      h();
    } catch {
      /* */
    }
  });
}

/** Call when studio transport plays — listen must pause. */
export function notifyStudioStarted(): void {
  studioTransportActive = true;
  listenPauseHandlers.forEach((h) => {
    try {
      h();
    } catch {
      /* */
    }
  });
}

export function notifyStudioStopped(): void {
  studioTransportActive = false;
}

export function isStudioTransportActive(): boolean {
  return studioTransportActive;
}
