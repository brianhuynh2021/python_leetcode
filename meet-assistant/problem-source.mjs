import { constants } from 'node:fs';
import { open, realpath } from 'node:fs/promises';
import { extname, relative, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = await realpath(fileURLToPath(new URL('../', import.meta.url)));
const textTypes = new Set('.md .txt .py .js .ts .jsx .tsx .java .go .rs .c .cc .cpp .h .hpp .cs .rb .swift .kt .sql'.split(' '));
const invalid = message => Object.assign(new Error(message), {status: 422});

export async function readProblem(source, signal) {
  if (typeof source !== 'string' || !source.trim() || source.length > 4096) throw invalid('Nhập đường dẫn file đề hoặc link LeetCode.');
  const input = source.trim();
  if (/^https?:\/\//i.test(input)) {
    const url = URL.parse(input);
    const slug = url?.pathname.match(/^\/problems\/([a-z0-9-]+)(?:\/|$)/)?.[1];
    if (!url || !['leetcode.com', 'www.leetcode.com'].includes(url.hostname) || !slug) throw invalid('Dùng link leetcode.com/problems/… hoặc đường dẫn file trong repo.');
    const response = await fetch('https://leetcode.com/graphql/', {
      method: 'POST', signal, headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({query: 'query Problem($slug: String!) { question(titleSlug: $slug) { title content } }', variables: {slug}})
    });
    if (!response.ok) throw invalid('LeetCode chưa cho đọc đề này (HTTP ' + response.status + ').');
    const problem = (await response.json()).data?.question;
    if (!problem?.content) throw invalid('Đề LeetCode không có nội dung công khai.');
    return problem.title + '\n' + problem.content;
  }

  const path = await realpath(resolve(root, input)).catch(() => { throw invalid('Không tìm thấy file đề trong repo.'); });
  const name = relative(root, path);
  const parts = name.split(sep);
  if (parts.some(part => part.startsWith('.')) || !textTypes.has(extname(name).toLowerCase()) ||
      /(?:api[_-]?key|credentials?|secrets?|private[_-]?key)/i.test(name)) {
    throw invalid('Chọn file đề hoặc file code trong repo.');
  }
  const file = await open(path, constants.O_RDONLY | constants.O_NONBLOCK | constants.O_NOFOLLOW);
  try {
    const info = await file.stat();
    if (!info.isFile() || info.size > 100_000) throw invalid('Chọn file văn bản dưới 100 KB.');
    const content = await file.readFile({encoding:'utf8', signal});
    if (!content.trim() || content.includes('\0')) throw invalid('File trống hoặc không phải văn bản.');
    if (/(?:AIza[\w-]{35}|\bAQ\.[\w.-]{24,}|\bsk-[\w-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)/.test(content)) throw invalid('File có chứa thông tin khóa. Chọn file đề khác.');
    return name + '\n\n' + content;
  } finally {
    await file.close();
  }
}
