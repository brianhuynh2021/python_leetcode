// Gemini streams one JSON GenerateContentResponse per SSE data record.
export async function* events(body) {
  let pending = '';
  for await (const chunk of body.pipeThrough(new TextDecoderStream())) {
    pending += chunk;
    let end;
    while ((end = pending.indexOf('\n')) !== -1) {
      const line = pending.slice(0, end).trimEnd();
      pending = pending.slice(end + 1);
      if (!line.startsWith('data:')) continue;
      const json = line.slice(5).trim();
      if (json && json !== '[DONE]') yield JSON.parse(json);
    }
  }
}
