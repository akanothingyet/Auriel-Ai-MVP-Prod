// Inject pgrep shim path for this process
const path = require('path');
const projectBin = path.join(__dirname, '..', 'bin');

// Ensure our bin directory is first in PATH
if (!process.env.PATH.startsWith(projectBin)) {
  process.env.PATH = `${projectBin}:${process.env.PATH}`;
}