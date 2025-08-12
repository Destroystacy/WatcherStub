#!/usr/bin/env node
/**
 * Abraham CUA Guacamole Driver
 * 
 * Provides browser automation for Guacamole-based remote desktop control.
 * Integrates with Abraham's orchestration system for secure laptop control.
 */

const { chromium } = require('playwright');
const fs = require('fs').promises;
const path = require('path');

class GuacamoleDriver {
    constructor(config) {
        this.config = {
            url: config.GUAC_URL || 'http://localhost:8080/guacamole',
            username: config.GUAC_USER || 'guacadmin',
            password: config.GUAC_PASS,
            connectionName: config.GUAC_CONN_NAME || 'Local VNC',
            headless: config.HEADLESS !== 'false',
            timeout: parseInt(config.TIMEOUT) || 30000,
            screenshotDir: config.SCREENSHOT_DIR || './cua/logs/screenshots',
            ...config
        };
        
        this.browser = null;
        this.page = null;
        this.canvas = null;
        this.sessionActive = false;
        this.runId = this.generateRunId();
    }

    generateRunId() {
        return `cua_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    }

    async initialize() {
        try {
            console.log(`[CUA-${this.runId}] Initializing Guacamole driver...`);
            
            // Launch browser
            this.browser = await chromium.launch({ 
                headless: this.config.headless,
                args: ['--no-sandbox', '--disable-setuid-sandbox']
            });
            
            this.page = await this.browser.newPage();
            
            // Set viewport for consistent behavior
            await this.page.setViewportSize({ width: 1920, height: 1080 });
            
            // Navigate to Guacamole
            await this.page.goto(this.config.url);
            
            console.log(`[CUA-${this.runId}] Browser launched, navigating to Guacamole...`);
            return true;
            
        } catch (error) {
            console.error(`[CUA-${this.runId}] Initialization failed:`, error.message);
            throw error;
        }
    }

    async login() {
        try {
            console.log(`[CUA-${this.runId}] Logging into Guacamole...`);
            
            // Wait for login form
            await this.page.waitForSelector('input[name="username"]', { timeout: this.config.timeout });
            
            // Fill login form
            await this.page.fill('input[name="username"]', this.config.username);
            await this.page.fill('input[name="password"]', this.config.password);
            
            // Submit login
            await this.page.click('input[type="submit"]');
            
            // Wait for connection list or dashboard
            await this.page.waitForLoadState('networkidle');
            
            console.log(`[CUA-${this.runId}] Login successful`);
            return true;
            
        } catch (error) {
            console.error(`[CUA-${this.runId}] Login failed:`, error.message);
            throw error;
        }
    }

    async connectToDesktop() {
        try {
            console.log(`[CUA-${this.runId}] Connecting to desktop: ${this.config.connectionName}`);
            
            // Look for connection by name
            const connectionSelector = `text="${this.config.connectionName}"`;
            await this.page.waitForSelector(connectionSelector, { timeout: this.config.timeout });
            
            // Click connection
            await this.page.click(connectionSelector);
            
            // Wait for VNC canvas to load
            await this.page.waitForSelector('canvas', { timeout: this.config.timeout });
            
            // Get the main canvas element
            this.canvas = await this.page.$('canvas');
            
            if (!this.canvas) {
                throw new Error('VNC canvas not found');
            }
            
            // Wait a moment for connection to stabilize
            await this.wait(2000);
            
            this.sessionActive = true;
            console.log(`[CUA-${this.runId}] Desktop connection established`);
            
            // Take initial screenshot
            await this.screenshot('connected');
            
            return true;
            
        } catch (error) {
            console.error(`[CUA-${this.runId}] Desktop connection failed:`, error.message);
            throw error;
        }
    }

    async clickPct(xPct, yPct) {
        if (!this.sessionActive || !this.canvas) {
            throw new Error('Session not active or canvas not available');
        }
        
        try {
            // Get canvas dimensions
            const canvasBox = await this.canvas.boundingBox();
            
            // Calculate absolute coordinates
            const x = canvasBox.x + (canvasBox.width * xPct);
            const y = canvasBox.y + (canvasBox.height * yPct);
            
            console.log(`[CUA-${this.runId}] Clicking at ${(xPct*100).toFixed(1)}%, ${(yPct*100).toFixed(1)}% (${x.toFixed(0)}, ${y.toFixed(0)})`);
            
            // Click at calculated position
            await this.page.mouse.click(x, y);
            
            return true;
            
        } catch (error) {
            console.error(`[CUA-${this.runId}] Click failed:`, error.message);
            throw error;
        }
    }

    async type(text) {
        if (!this.sessionActive) {
            throw new Error('Session not active');
        }
        
        try {
            console.log(`[CUA-${this.runId}] Typing: "${text}"`);
            await this.page.keyboard.type(text);
            return true;
            
        } catch (error) {
            console.error(`[CUA-${this.runId}] Type failed:`, error.message);
            throw error;
        }
    }

    async key(keyName) {
        if (!this.sessionActive) {
            throw new Error('Session not active');
        }
        
        try {
            console.log(`[CUA-${this.runId}] Pressing key: ${keyName}`);
            await this.page.keyboard.press(keyName);
            return true;
            
        } catch (error) {
            console.error(`[CUA-${this.runId}] Key press failed:`, error.message);
            throw error;
        }
    }

    async wait(ms) {
        console.log(`[CUA-${this.runId}] Waiting ${ms}ms...`);
        await new Promise(resolve => setTimeout(resolve, ms));
        return true;
    }

    async screenshot(tag = 'screenshot') {
        try {
            // Ensure screenshot directory exists
            await fs.mkdir(this.config.screenshotDir, { recursive: true });
            
            // Generate filename with timestamp and tag
            const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
            const filename = `${this.runId}_${timestamp}_${tag}.png`;
            const filepath = path.join(this.config.screenshotDir, filename);
            
            // Take screenshot
            await this.page.screenshot({ path: filepath });
            
            console.log(`[CUA-${this.runId}] Screenshot saved: ${filename}`);
            return filename;
            
        } catch (error) {
            console.error(`[CUA-${this.runId}] Screenshot failed:`, error.message);
            throw error;
        }
    }

    async dragPct(fromXPct, fromYPct, toXPct, toYPct) {
        if (!this.sessionActive || !this.canvas) {
            throw new Error('Session not active or canvas not available');
        }
        
        try {
            const canvasBox = await this.canvas.boundingBox();
            
            // Calculate coordinates
            const fromX = canvasBox.x + (canvasBox.width * fromXPct);
            const fromY = canvasBox.y + (canvasBox.height * fromYPct);
            const toX = canvasBox.x + (canvasBox.width * toXPct);
            const toY = canvasBox.y + (canvasBox.height * toYPct);
            
            console.log(`[CUA-${this.runId}] Dragging from ${(fromXPct*100).toFixed(1)}%, ${(fromYPct*100).toFixed(1)}% to ${(toXPct*100).toFixed(1)}%, ${(toYPct*100).toFixed(1)}%`);
            
            // Perform drag
            await this.page.mouse.move(fromX, fromY);
            await this.page.mouse.down();
            await this.page.mouse.move(toX, toY);
            await this.page.mouse.up();
            
            return true;
            
        } catch (error) {
            console.error(`[CUA-${this.runId}] Drag failed:`, error.message);
            throw error;
        }
    }

    async waitForStableFrame(ms = 300) {
        console.log(`[CUA-${this.runId}] Waiting for stable frame (${ms}ms)...`);
        await this.wait(ms);
        return true;
    }

    async getHelpers() {
        return {
            clickPct: this.clickPct.bind(this),
            type: this.type.bind(this),
            key: this.key.bind(this),
            wait: this.wait.bind(this),
            screenshot: this.screenshot.bind(this),
            dragPct: this.dragPct.bind(this),
            waitForStableFrame: this.waitForStableFrame.bind(this)
        };
    }

    async disconnect() {
        try {
            console.log(`[CUA-${this.runId}] Disconnecting session...`);
            
            this.sessionActive = false;
            
            if (this.browser) {
                await this.browser.close();
            }
            
            console.log(`[CUA-${this.runId}] Session disconnected`);
            return true;
            
        } catch (error) {
            console.error(`[CUA-${this.runId}] Disconnect failed:`, error.message);
            throw error;
        }
    }

    async createSession() {
        await this.initialize();
        await this.login();
        await this.connectToDesktop();
        return this.getHelpers();
    }
}

module.exports = GuacamoleDriver;