import { buildTurning } from '../assembly/turning.js';
import ASSEMBLY, { TRACK } from './assembly.js';

export const buildSnowflake = (loadPart, onProgress, opts) => buildTurning({ ASSEMBLY, TRACK }, 'z', loadPart, onProgress, opts);
