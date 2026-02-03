/**
 * Configuration Module
 * 
 * Loads and validates global configuration from autovid.config.json
 * Supports environment variable overrides for asset paths and LLM settings
 */

import * as fs from 'fs';
import * as path from 'path';

export interface AutoVIdConfig {
    $schema?: string;
    version: string;
    name: string;
    description: string;
    llm: LLMConfig;
    transcription: TranscriptionConfig;
    assets: AssetsConfig;
    retention: RetentionConfig;
    output: OutputConfig;
    projectStructure: ProjectStructureConfig;
    resolveExport: ResolveExportConfig;
}

export interface LLMConfig {
    provider: 'groq' | 'openrouter';
    model: string;
    temperature?: number;
}

export interface AssetsConfig {
    music_library: string;
    sfx_library: string;
    broll_library: string;
    screen_recordings: string;
}

export interface TranscriptionConfig {
    provider: 'groq';
    model: string;
}

export interface OutputConfig {
    resolution: string;
    fps: number;
    codec: string;
    crf: number;
    preset: string;
}

export interface ProjectStructureConfig {
    [key: string]: string | string[] | ProjectFolderConfig;
}

export interface ProjectFolderConfig {
    [key: string]: string[];
}

export interface ResolveExportConfig {
    format: string;
    includeAudioTracks: boolean;
    includeVideoTrack: boolean;
}

export interface VideoConfig {
    maxDurationMinutes: number;
    supportedFormats: string[];
    defaultCodec: string;
}

export interface AudioConfig {
    supportedFormats: string[];
}

export interface ProvidersConfig {
    primary: string;
    fallback: string;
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

/**
 * Get environment variable with fallback to undefined
 */
function getEnvVar(key: string): string | undefined {
    return process.env[key];
}

/**
 * Apply environment variable overrides to asset paths
 */
function applyEnvOverrides(config: AutoVIdConfig): AutoVIdConfig {
    // Override asset paths from environment variables
    if (config.assets) {
        const envOverrides: (keyof AssetsConfig)[] = [
            'music_library',
            'sfx_library',
            'broll_library',
            'screen_recordings'
        ];

        for (const key of envOverrides) {
            const envKey = `AUTOVID_ASSET_${key.toUpperCase()}`;
            const envValue = getEnvVar(envKey);
            if (envValue) {
                config.assets[key] = envValue;
            }
        }
    }

    // Override LLM provider from environment variable
    if (config.llm) {
        const envProvider = getEnvVar('AUTOVID_LLM_PROVIDER');
        if (envProvider && (envProvider === 'groq' || envProvider === 'openrouter')) {
            config.llm.provider = envProvider;
        }

        const envModel = getEnvVar('AUTOVID_LLM_MODEL');
        if (envModel) {
            config.llm.model = envModel;
        }
    }

    return config;
}

export function loadConfig(configPath?: string): AutoVIdConfig {
    if (cachedConfig) {
        return cachedConfig;
    }

    const searchPaths = [
        configPath,
        path.join(process.cwd(), 'autovid.config.json'),
        path.join(process.env.HOME || '', '.autovid.config.json'),
        path.join(process.env.USERPROFILE || '', '.autovid.config.json'),
    ].filter(Boolean) as string[];

    let foundPath: string | null = null;
    for (const p of searchPaths) {
        if (fs.existsSync(p)) {
            foundPath = p;
            break;
        }
    }

    if (!foundPath) {
        throw new Error('autovid.config.json not found. Please create it in project root or home directory.');
    }

    const fileContent = fs.readFileSync(foundPath, 'utf-8');
    const config = JSON.parse(fileContent) as AutoVIdConfig;

    // Apply environment variable overrides
    const configWithOverrides = applyEnvOverrides(config);

    // Validate required fields
    validateConfig(configWithOverrides);

    cachedConfig = configWithOverrides;
    return configWithOverrides;
}

function validateConfig(config: AutoVIdConfig): void {
    // Validate required sections
    if (!config.llm) {
        throw new Error('Invalid configuration: missing llm section');
    }
    if (!config.assets) {
        throw new Error('Invalid configuration: missing assets section');
    }
    if (!config.transcription || !config.retention || !config.output) {
        throw new Error('Invalid configuration: missing required sections');
    }

    // Validate required asset paths
    if (!config.assets.music_library) {
        throw new Error('Config must include assets.music_library path');
    }
    if (!config.assets.sfx_library) {
        throw new Error('Config must include assets.sfx_library path');
    }

    // Validate LLM settings
    if (!config.llm.provider) {
        throw new Error('Config must include llm.provider');
    }
    if (!config.llm.model) {
        throw new Error('Config must include llm.model');
    }

    // Validate output settings
    if (!config.output.resolution) {
        throw new Error('Config must include output.resolution');
    }
    if (!config.output.fps) {
        throw new Error('Config must include output.fps');
    }
}

/**
 * Get asset paths from configuration
 * Reads from config, supports environment variable overrides
 */
export function getAssetPaths(): AssetsConfig {
    const config = loadConfig();
    return config.assets;
}

/**
 * Get LLM configuration
 * Reads from config, supports environment variable overrides
 */
export function getLLMConfig(): LLMConfig {
    const config = loadConfig();
    return config.llm;
}

/**
 * Get Transcription configuration
 */
export function getTranscriptionConfig(): TranscriptionConfig {
    const config = loadConfig();
    return config.transcription;
}

/**
 * Get Output configuration
 */
export function getOutputConfig(): OutputConfig {
    const config = loadConfig();
    return config.output;
}

/**
 * Get Resolve export configuration
 */
export function getResolveExportConfig(): ResolveExportConfig {
    const config = loadConfig();
    return config.resolveExport;
}

/**
 * Get project structure configuration
 */
export function getProjectStructure(): ProjectStructureConfig {
    const config = loadConfig();
    return config.projectStructure;
}

/**
 * Clear cached config (useful for testing)
 */
export function clearConfigCache(): void {
    cachedConfig = null;
}

export function getConfig(): AutoVIdConfig {
    return loadConfig();
}
