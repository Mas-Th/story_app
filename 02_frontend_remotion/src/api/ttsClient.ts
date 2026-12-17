const TTS_API = "http://127.0.0.1:8000/api/v1";

export type TtsVoice = {
  voice_id: string;
  label: string;
};

export type TtsVoiceList = {
  engine: string;
  voices: TtsVoice[];
};

async function errorMessage(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: string };
    return body.detail ?? `TTS API returned HTTP ${response.status}`;
  } catch {
    return `TTS API returned HTTP ${response.status}`;
  }
}

export async function fetchTtsVoices(signal?: AbortSignal): Promise<TtsVoiceList> {
  const response = await fetch(`${TTS_API}/tts/voices`, { signal });
  if (!response.ok) throw new Error(await errorMessage(response));
  return (await response.json()) as TtsVoiceList;
}

export async function generateTtsAudio(
  text: string,
  voiceId?: string,
  signal?: AbortSignal,
): Promise<Blob> {
  const response = await fetch(`${TTS_API}/tts/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, ...(voiceId ? { voice_id: voiceId } : {}) }),
    signal,
  });
  if (!response.ok) throw new Error(await errorMessage(response));
  return response.blob();
}
