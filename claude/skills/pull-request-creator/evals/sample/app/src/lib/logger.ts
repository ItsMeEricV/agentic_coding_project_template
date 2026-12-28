type Fields = Record<string, string | number>;

function write(level: 'info' | 'error', event: string, fields: Fields) {
  process.stdout.write(`${JSON.stringify({ level, event, ...fields })}\n`);
}

export const logger = {
  info: (event: string, fields: Fields) => write('info', event, fields),
  error: (event: string, fields: Fields) => write('error', event, fields),
};
