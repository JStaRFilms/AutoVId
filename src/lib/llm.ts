/**
 * LLM Integration Module
 * 
 * Handles provider switching between Groq and OpenRouter
 * Supports Groq API free tier with rate limit awareness (20 RPM)
 * Reads configuration from autovid.config.json
 */

import { getLLMConfig, LLMConfig } from './config';

export type LLMProvider = 'groq' | 'openrouter';

export interface LLMOptions {
    provider?: LLMProvider;
    model?: string;
    temperature?: number;
    maxTokens?: number;
}

export interface LLMResponse {
    text: string;
    usage: {
        promptTokens: number;
        completionTokens: number;
        totalTokens: number;
    };
    provider: LLMProvider;
    model: string;
}

// Default models per provider
const DEFAULT_MODELS: Record<LLMProvider, string> = {
    groq: 'llama-3.3-70b-versatile',
    openrouter: 'arcee-ai/trinity-large-preview:free'
};

// Rate limits (requests per minute)
const RATE_LIMITS: Record<LLMProvider, number> = {
    groq: 20,  // Free tier
    openrouter: 10
};

/**
 * Get API key for a provider from environment variables
 */
function getApiKey(provider: LLMProvider): string | undefined {
    const keys: Record<LLMProvider, string | undefined> = {
        groq: process.env.GROQ_API_KEY,
        openrouter: process.env.OPENROUTER_API_KEY
    };
    return keys[provider];
}

/**
 * Call Groq API for text completion
 */
async function callGroq(
    prompt: string,
    model: string,
    temperature: number,
    maxTokens: number
): Promise<LLMResponse> {
    const apiKey = getApiKey('groq');

    if (!apiKey) {
        throw new Error('GROQ_API_KEY not set in environment variables');
    }

    const response = await fetch('https://api.groq.com/openai/v1/chat/completions', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${apiKey}`
        },
        body: JSON.stringify({
            model,
            messages: [
                {
                    role: 'user',
                    content: prompt
                }
            ],
            temperature,
            max_tokens: maxTokens
        })
    });

    if (!response.ok) {
        const error = await response.text();
        throw new Error(`Groq API error: ${response.status} - ${error}`);
    }

    const data = await response.json();

    return {
        text: data.choices[0]?.message?.content || '',
        usage: {
            promptTokens: data.usage?.prompt_tokens || 0,
            completionTokens: data.usage?.completion_tokens || 0,
            totalTokens: data.usage?.total_tokens || 0
        },
        provider: 'groq',
        model
    };
}

/**
 * Call OpenRouter API for text completion
 */
async function callOpenRouter(
    prompt: string,
    model: string,
    temperature: number,
    maxTokens: number
): Promise<LLMResponse> {
    const apiKey = getApiKey('openrouter');

    if (!apiKey) {
        throw new Error('OPENROUTER_API_KEY not set in environment variables');
    }

    const response = await fetch('https://openrouter.ai/api/v1/chat/completions', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${apiKey}`,
            'HTTP-Referer': 'https://autovid.io',
            'X-Title': 'AutoVId'
        },
        body: JSON.stringify({
            model,
            messages: [
                {
                    role: 'user',
                    content: prompt
                }
            ],
            temperature,
            max_tokens: maxTokens
        })
    });

    if (!response.ok) {
        const error = await response.text();
        throw new Error(`OpenRouter API error: ${response.status} - ${error}`);
    }

    const data = await response.json();

    return {
        text: data.choices[0]?.message?.content || '',
        usage: {
            promptTokens: data.usage?.prompt_tokens || 0,
            completionTokens: data.usage?.completion_tokens || 0,
            totalTokens: data.usage?.total_tokens || 0
        },
        provider: 'openrouter',
        model
    };
}

/**
 * Analyze text with LLM using configured provider
 * Reads provider and model from config, with env var override support
 * 
 * @param prompt - The prompt to send to the LLM
 * @param options - Configuration options for the LLM call
 * @returns Parsed text response from the LLM
 */
export async function analyzeWithLLM(
    prompt: string,
    options: LLMOptions = {}
): Promise<string> {
    // Get config settings
    const config = getLLMConfig();

    // Determine provider: options > env var > config
    const envProvider = process.env.AUTOVID_LLM_PROVIDER;
    const provider: LLMProvider = options.provider ||
        (envProvider === 'groq' || envProvider === 'openrouter' ? envProvider : config.provider) as LLMProvider;

    // Determine model: options > env var > config
    const envModel = process.env.AUTOVID_LLM_MODEL;
    const model = options.model || envModel || config.model;

    const temperature = options.temperature ?? config.temperature ?? 0.2;
    const maxTokens = options.maxTokens ?? 1024;

    let response: LLMResponse;

    switch (provider) {
        case 'groq':
            response = await callGroq(prompt, model, temperature, maxTokens);
            break;
        case 'openrouter':
            response = await callOpenRouter(prompt, model, temperature, maxTokens);
            break;
        default:
            throw new Error(`Unknown LLM provider: ${provider}`);
    }

    return response.text;
}

/**
 * Analyze transcript for video editing opportunities
 * 
 * @param transcript - The transcript text to analyze
 * @param rules - List of retention rules to apply
 * @param options - LLM configuration options
 * @returns Edit suggestions in JSON format
 */
export async function analyzeTranscript(
    transcript: string,
    rules: string[],
    options: LLMOptions = {}
): Promise<string> {
    const prompt = `
You are an expert YouTube editor following the AutoVId methodology.

## YOUR TASK:
Analyze the following transcript for video editing opportunities.

## RETENTION RULES TO APPLY:
${rules.map((rule, i) => `${i + 1}. ${rule}`).join('\n')}

## TRANSCRIPT TO ANALYZE:
${transcript}

## OUTPUT FORMAT:
Provide your analysis in valid JSON format:
{
  "cut_points": [{"timestamp": number, "reason": "string"}],
  "broll_requirements": [{"timestamp": number, "duration": number, "topic": "string"}],
  "emphasis_words": ["word1", "word2"],
  "hook_quality": {"score": number, "feedback": "string"},
  "retention_warnings": [{"timestamp": number, "issue": "string", "severity": "low|medium|high"}],
  "disc_analysis": {"dominant": "string", "influential": "string", "conscientious": "string", "steady": "string"}
}

Only return valid JSON, no other text.
    `.trim();

    return analyzeWithLLM(prompt, { ...options, temperature: 0.2 });
}

/**
 * Get rate limit status for a provider
 */
export function getRateLimitStatus(provider: LLMProvider): { limit: number; remaining: number } {
    const limit = RATE_LIMITS[provider];
    // In a real implementation, track request counts with a rate limiter
    return { limit, remaining: limit };
}

/**
 * Check if a provider is configured with API key
 */
export function isProviderConfigured(provider: LLMProvider): boolean {
    return !!getApiKey(provider);
}

/**
 * Get list of configured providers
 */
export function getConfiguredProviders(): LLMProvider[] {
    const configured: LLMProvider[] = [];
    for (const provider of ['groq', 'openrouter'] as LLMProvider[]) {
        if (isProviderConfigured(provider)) {
            configured.push(provider);
        }
    }
    return configured;
}
