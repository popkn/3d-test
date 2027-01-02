import { buildTurning } from '../assembly/turning.js';
import ASSEMBLY, { TRACK } from './assembly.js';

export const buildLighthouse = (loadPart, onProgress, opts) => buildTurning({ ASSEMBLY, TRACK }, 'y', loadPart, onProgress, opts);
