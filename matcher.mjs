import {buildTitleFilter} from './third_party/career_ops/title-keywords.mjs';
import {readFileSync} from 'node:fs';
const config = JSON.parse(readFileSync(new URL('./titles.json',import.meta.url)));
const filter = buildTitleFilter(config);
console.log(JSON.stringify(JSON.parse(readFileSync(0, 'utf8')).map(t => Boolean(filter(t)))));
