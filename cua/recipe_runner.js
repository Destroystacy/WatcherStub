#!/usr/bin/env node
/**
 * Abraham CUA Recipe Runner
 * 
 * Executes CUA recipes with full logging and integration with Abraham's systems.
 */

const GuacamoleDriver = require('./drivers/guac_driver');
const fs = require('fs').promises;
const path = require('path');

class CUARecipeRunner {
    constructor(config = {}) {
        this.config = {
            timeout: 300000, // 5 minutes default
            logDir: './cua/logs/runs',
            allowedRecipes: null, // null = all allowed, array = allowlist
            ...config
        };
        
        this.runId = `recipe_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
        this.startTime = new Date();
        this.logs = [];
        this.screenshots = [];
        this.driver = null;
    }

    log(message, level = 'INFO') {
        const timestamp = new Date().toISOString();
        const logEntry = { timestamp, level, message, runId: this.runId };
        
        this.logs.push(logEntry);
        console.log(`[${level}] [${this.runId}] ${message}`);
    }

    async validateRecipe(recipePath) {
        try {
            // Check if recipe exists
            const stats = await fs.stat(recipePath);
            if (!stats.isFile()) {
                throw new Error('Recipe path is not a file');
            }

            // Check allowlist if configured
            if (this.config.allowedRecipes) {
                const recipeName = path.basename(recipePath, '.js');
                if (!this.config.allowedRecipes.includes(recipeName)) {
                    throw new Error(`Recipe ${recipeName} not in allowlist`);
                }
            }

            // Try to require the recipe to check syntax
            const recipe = require(path.resolve(recipePath));
            if (typeof recipe !== 'function') {
                throw new Error('Recipe must export a function');
            }

            return true;

        } catch (error) {
            throw new Error(`Recipe validation failed: ${error.message}`);
        }
    }

    async loadEnvironmentConfig() {
        try {
            // Load configuration from various sources
            const configPaths = [
                './cua/config/connection.env',
                './config.env',
                './.env'
            ];

            let config = {};

            for (const configPath of configPaths) {
                try {
                    const envContent = await fs.readFile(configPath, 'utf8');
                    const envVars = this.parseEnvFile(envContent);
                    config = { ...config, ...envVars };
                } catch (error) {
                    // File doesn't exist, continue
                }
            }

            // Add environment variables
            config = { ...config, ...process.env };

            this.log(`Loaded configuration from ${configPaths.length} sources`);
            return config;

        } catch (error) {
            this.log(`Configuration loading failed: ${error.message}`, 'WARN');
            return process.env;
        }
    }

    parseEnvFile(content) {
        const vars = {};
        const lines = content.split('\n');
        
        for (const line of lines) {
            const trimmed = line.trim();
            if (trimmed && !trimmed.startsWith('#')) {
                const [key, ...valueParts] = trimmed.split('=');
                if (key && valueParts.length > 0) {
                    vars[key.trim()] = valueParts.join('=').trim();
                }
            }
        }
        
        return vars;
    }

    async executeRecipe(recipePath, args = {}) {
        let success = false;
        let error = null;
        let result = null;

        try {
            this.log(`Starting recipe execution: ${recipePath}`);

            // Validate recipe
            await this.validateRecipe(recipePath);
            this.log('Recipe validation passed');

            // Load configuration
            const config = await this.loadEnvironmentConfig();
            
            // Initialize driver
            this.driver = new GuacamoleDriver(config);
            this.log('Driver initialized');

            // Create driver session
            const helpers = await this.driver.createSession();
            this.log('Driver session created');

            // Load and execute recipe
            const recipe = require(path.resolve(recipePath));
            
            // Set timeout for recipe execution
            const timeoutPromise = new Promise((_, reject) => {
                setTimeout(() => reject(new Error('Recipe execution timeout')), this.config.timeout);
            });

            // Execute recipe with timeout
            result = await Promise.race([
                recipe({ ...helpers, args, log: this.log.bind(this) }),
                timeoutPromise
            ]);

            success = true;
            this.log('Recipe execution completed successfully');

        } catch (err) {
            error = err;
            success = false;
            this.log(`Recipe execution failed: ${err.message}`, 'ERROR');
        } finally {
            // Clean up driver
            if (this.driver) {
                try {
                    await this.driver.disconnect();
                    this.log('Driver disconnected');
                } catch (err) {
                    this.log(`Driver disconnect failed: ${err.message}`, 'WARN');
                }
            }
        }

        // Save execution log
        await this.saveExecutionLog(recipePath, args, success, error, result);

        if (!success) {
            throw error;
        }

        return result;
    }

    async saveExecutionLog(recipePath, args, success, error, result) {
        try {
            // Ensure log directory exists
            await fs.mkdir(this.config.logDir, { recursive: true });

            // Create execution summary
            const executionLog = {
                runId: this.runId,
                recipePath,
                args,
                startTime: this.startTime.toISOString(),
                endTime: new Date().toISOString(),
                duration: Date.now() - this.startTime.getTime(),
                success,
                error: error ? {
                    message: error.message,
                    stack: error.stack
                } : null,
                result,
                logs: this.logs,
                screenshots: this.screenshots
            };

            // Save to file
            const logFileName = `${this.runId}.json`;
            const logPath = path.join(this.config.logDir, logFileName);
            
            await fs.writeFile(logPath, JSON.stringify(executionLog, null, 2));
            
            this.log(`Execution log saved: ${logFileName}`);

            // Also integrate with Abraham's logging system if available
            try {
                await this.integrateWithAbrahamLogging(executionLog);
            } catch (err) {
                this.log(`Abraham integration failed: ${err.message}`, 'WARN');
            }

        } catch (err) {
            this.log(`Failed to save execution log: ${err.message}`, 'ERROR');
        }
    }

    async integrateWithAbrahamLogging(executionLog) {
        try {
            // Try to integrate with Abraham's audit system
            const auditPath = './audit';
            const statusPath = './status.json';

            // Update status.json if it exists
            try {
                const status = JSON.parse(await fs.readFile(statusPath, 'utf8'));
                
                if (!status.cua_activity) {
                    status.cua_activity = [];
                }
                
                status.cua_activity.unshift({
                    runId: executionLog.runId,
                    recipe: path.basename(executionLog.recipePath),
                    success: executionLog.success,
                    duration: executionLog.duration,
                    timestamp: executionLog.endTime
                });

                // Keep only last 10 entries
                status.cua_activity = status.cua_activity.slice(0, 10);
                
                await fs.writeFile(statusPath, JSON.stringify(status, null, 2));
                
                this.log('Abraham status integration completed');
                
            } catch (err) {
                // status.json doesn't exist or isn't valid JSON
                this.log('No Abraham status file found for integration');
            }

        } catch (err) {
            throw new Error(`Abraham logging integration failed: ${err.message}`);
        }
    }
}

// CLI interface
async function main() {
    const args = process.argv.slice(2);
    
    if (args.length === 0) {
        console.log('Usage: node recipe_runner.js <recipe_path> [args...]');
        console.log('Example: node recipe_runner.js recipes/notepad_demo.js');
        process.exit(1);
    }

    const recipePath = args[0];
    const recipeArgs = args.slice(1);

    try {
        const runner = new CUARecipeRunner();
        const result = await runner.executeRecipe(recipePath, { cliArgs: recipeArgs });
        
        console.log('\nRecipe execution completed successfully!');
        if (result) {
            console.log('Result:', result);
        }
        
        process.exit(0);
        
    } catch (error) {
        console.error('\nRecipe execution failed!');
        console.error('Error:', error.message);
        process.exit(1);
    }
}

// Run if called directly
if (require.main === module) {
    main().catch(console.error);
}

module.exports = CUARecipeRunner;