/**
 * Configuration Module
 * 
 * Loads and validates global configuration from autovid.config.json
 */

import * as fs from 'fs';
import * as path from 'path';

export interface AutoVIdConfig {
    name: string;
    version: string;
    description: string;
    video: VideoConfig;
    audio: AudioConfig;
    retention: RetentionConfig;
    providers: ProvidersConfig;
}

export interface VideoConfig {
    maxDurationMinutes: number;
    supportedFormats: string[];
    defaultCodec: string;
}

export interface AudioConfig {
    supportedFormats: string[];
}

export interface RetentionConfig {
    cutIntervalSeconds: number;
    patternInterruptIntervalSeconds: number;
}

export interface ProvidersConfig {
    primary: string;
    fallback: string;
}

let cachedConfig: AutoVIdConfig | null = null;

export function loadConfig(): AutoVIdConfig {
    if (cachedConfig) {
        return cachedConfig;
    }

    const configPath = path.join(process.cwd(), 'autovid.config.json');

    if (!fs.existsSync(configPath)) {
        throw new Error(`Configuration file not found: ${configPath}`);
    }

    const fileContent = fs.readFileSync(configPath, 'utf-8');
    const config = JSON.parse(fileContent) as AutoVIdConfig;

    // Validate required fields
    if (!config.video || !config.audio || !config.retention || !config.providers) {
        throw new Error('Invalid configuration: missing required sections');
    }

    cachedConfig = config;
    return config;
}

export function getConfig(): AutoVIdConfig {
    return loadConfig();
}
