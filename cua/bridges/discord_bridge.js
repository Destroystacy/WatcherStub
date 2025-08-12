#!/usr/bin/env node
/**
 * Abraham CUA Discord Bridge
 * 
 * Enables Discord command integration for CUA Direct Link.
 * Allows triggering laptop automation from Discord channels.
 */

const CUARecipeRunner = require('../recipe_runner');
const fs = require('fs').promises;
const path = require('path');

class CUADiscordBridge {
    constructor(config = {}) {
        this.config = {
            botToken: config.DISCORD_BOT_TOKEN,
            allowedChannels: config.DISCORD_ALLOWED_CHANNELS?.split(',') || [],
            allowedUsers: config.DISCORD_ALLOWED_USERS?.split(',') || [],
            commandPrefix: config.DISCORD_COMMAND_PREFIX || '!cua',
            ...config
        };
        
        this.client = null;
        this.runningRecipes = new Map();
    }

    async initialize() {
        try {
            // This would integrate with Discord.js if available
            console.log('CUA Discord Bridge initialized');
            console.log(`Command prefix: ${this.config.commandPrefix}`);
            console.log(`Allowed channels: ${this.config.allowedChannels.length}`);
            
            return true;
            
        } catch (error) {
            console.error('Discord bridge initialization failed:', error.message);
            throw error;
        }
    }

    async handleCommand(message, args) {
        try {
            // Parse command
            const [action, ...params] = args;
            
            switch (action) {
                case 'run':
                    return await this.handleRunCommand(message, params);
                    
                case 'list':
                    return await this.handleListCommand(message);
                    
                case 'status':
                    return await this.handleStatusCommand(message);
                    
                case 'stop':
                    return await this.handleStopCommand(message, params);
                    
                default:
                    return await this.handleHelpCommand(message);
            }
            
        } catch (error) {
            console.error('Command handling failed:', error.message);
            return `❌ Command failed: ${error.message}`;
        }
    }

    async handleRunCommand(message, params) {
        if (params.length === 0) {
            return '❌ Please specify a recipe name. Use `!cua list` to see available recipes.';
        }
        
        const recipeName = params[0];
        const recipeArgs = this.parseRecipeArgs(params.slice(1));
        
        try {
            // Check if user is allowed to run recipes
            if (!this.isUserAllowed(message.author.id)) {
                return '❌ You are not authorized to run CUA recipes.';
            }
            
            // Check if recipe exists
            const recipePath = path.join(__dirname, '..', 'recipes', `${recipeName}.js`);
            const recipeExists = await this.fileExists(recipePath);
            
            if (!recipeExists) {
                return `❌ Recipe '${recipeName}' not found. Use \`!cua list\` to see available recipes.`;
            }
            
            // Start recipe execution
            const runner = new CUARecipeRunner();
            const runId = runner.runId;
            
            // Store running recipe info
            this.runningRecipes.set(runId, {
                recipeName,
                userId: message.author.id,
                channelId: message.channel.id,
                startTime: new Date()
            });
            
            // Send initial response
            await message.reply(`🚀 Starting recipe '${recipeName}' (Run ID: ${runId})`);
            
            // Execute recipe asynchronously
            runner.executeRecipe(recipePath, recipeArgs)
                .then(result => {
                    this.runningRecipes.delete(runId);
                    message.channel.send(`✅ Recipe '${recipeName}' completed successfully!\n\`\`\`json\n${JSON.stringify(result, null, 2)}\n\`\`\``);
                })
                .catch(error => {
                    this.runningRecipes.delete(runId);
                    message.channel.send(`❌ Recipe '${recipeName}' failed: ${error.message}`);
                });
            
            return null; // Already sent response
            
        } catch (error) {
            return `❌ Failed to start recipe: ${error.message}`;
        }
    }

    async handleListCommand(message) {
        try {
            const recipesDir = path.join(__dirname, '..', 'recipes');
            const files = await fs.readdir(recipesDir);
            const recipes = files.filter(file => file.endsWith('.js')).map(file => file.replace('.js', ''));
            
            if (recipes.length === 0) {
                return '📝 No recipes available.';
            }
            
            const recipeList = recipes.map(recipe => `• ${recipe}`).join('\n');
            return `📝 **Available CUA Recipes:**\n\`\`\`\n${recipeList}\n\`\`\``;
            
        } catch (error) {
            return `❌ Failed to list recipes: ${error.message}`;
        }
    }

    async handleStatusCommand(message) {
        try {
            const runningCount = this.runningRecipes.size;
            const runningList = Array.from(this.runningRecipes.entries())
                .map(([runId, info]) => `• ${info.recipeName} (${runId.slice(-8)})`)
                .join('\n');
            
            let status = `📊 **CUA System Status**\n`;
            status += `Running recipes: ${runningCount}\n`;
            
            if (runningCount > 0) {
                status += `\n**Currently Running:**\n\`\`\`\n${runningList}\n\`\`\``;
            }
            
            return status;
            
        } catch (error) {
            return `❌ Failed to get status: ${error.message}`;
        }
    }

    async handleStopCommand(message, params) {
        if (params.length === 0) {
            return '❌ Please specify a run ID or "all" to stop all recipes.';
        }
        
        const target = params[0];
        
        if (target === 'all') {
            const count = this.runningRecipes.size;
            this.runningRecipes.clear();
            return `🛑 Stopped ${count} running recipe(s).`;
        }
        
        // Find recipe by partial run ID
        const matchingRuns = Array.from(this.runningRecipes.entries())
            .filter(([runId]) => runId.includes(target));
        
        if (matchingRuns.length === 0) {
            return `❌ No running recipe found with ID containing '${target}'.`;
        }
        
        if (matchingRuns.length > 1) {
            const matches = matchingRuns.map(([runId]) => runId.slice(-8)).join(', ');
            return `❌ Multiple recipes match '${target}': ${matches}. Please be more specific.`;
        }
        
        const [runId, info] = matchingRuns[0];
        this.runningRecipes.delete(runId);
        
        return `🛑 Stopped recipe '${info.recipeName}' (${runId.slice(-8)}).`;
    }

    async handleHelpCommand(message) {
        const help = `
🤖 **Abraham CUA Direct Link Commands**

\`${this.config.commandPrefix} run <recipe> [args]\` - Run a CUA recipe
\`${this.config.commandPrefix} list\` - List available recipes
\`${this.config.commandPrefix} status\` - Show system status
\`${this.config.commandPrefix} stop <run_id|all>\` - Stop running recipe(s)
\`${this.config.commandPrefix} help\` - Show this help

**Examples:**
\`${this.config.commandPrefix} run notepad_demo\`
\`${this.config.commandPrefix} run base44_export --date_range "2024-01-01"\`
`;
        
        return help;
    }

    parseRecipeArgs(params) {
        const args = {};
        
        for (let i = 0; i < params.length; i += 2) {
            const key = params[i];
            const value = params[i + 1];
            
            if (key && key.startsWith('--') && value) {
                args[key.substring(2)] = value;
            }
        }
        
        return args;
    }

    isUserAllowed(userId) {
        if (this.config.allowedUsers.length === 0) {
            return true; // No restrictions
        }
        
        return this.config.allowedUsers.includes(userId);
    }

    isChannelAllowed(channelId) {
        if (this.config.allowedChannels.length === 0) {
            return true; // No restrictions
        }
        
        return this.config.allowedChannels.includes(channelId);
    }

    async fileExists(filePath) {
        try {
            await fs.access(filePath);
            return true;
        } catch {
            return false;
        }
    }
}

// Example Discord.js integration (commented out - would need discord.js package)
/*
const { Client, GatewayIntentBits } = require('discord.js');

async function initializeDiscordBot() {
    const bridge = new CUADiscordBridge(process.env);
    await bridge.initialize();
    
    const client = new Client({
        intents: [GatewayIntentBits.Guilds, GatewayIntentBits.GuildMessages, GatewayIntentBits.MessageContent]
    });
    
    client.on('messageCreate', async (message) => {
        if (message.author.bot) return;
        
        if (!message.content.startsWith(bridge.config.commandPrefix)) return;
        
        if (!bridge.isChannelAllowed(message.channel.id)) {
            return message.reply('❌ CUA commands not allowed in this channel.');
        }
        
        const args = message.content.slice(bridge.config.commandPrefix.length).trim().split(/\s+/);
        const response = await bridge.handleCommand(message, args);
        
        if (response) {
            message.reply(response);
        }
    });
    
    client.login(bridge.config.botToken);
}

if (require.main === module) {
    initializeDiscordBot().catch(console.error);
}
*/

module.exports = CUADiscordBridge;