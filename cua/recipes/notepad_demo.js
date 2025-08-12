/**
 * Abraham CUA Recipe: Notepad Demo
 * 
 * Basic demonstration recipe that opens Notepad and types a message.
 * This serves as a template for more complex automation recipes.
 */

module.exports = async function notepadDemo({ clickPct, type, key, wait, screenshot, log }) {
    log('Starting Notepad demo recipe');
    
    try {
        // Take initial screenshot
        await screenshot('initial_desktop');
        
        // Open Start menu
        log('Opening Start menu');
        await clickPct(0.02, 0.98); // Bottom left corner (Start button)
        await wait(500);
        
        // Type "notepad" to search
        log('Searching for Notepad');
        await type('notepad');
        await wait(500);
        await screenshot('start_menu_search');
        
        // Press Enter to launch Notepad
        log('Launching Notepad');
        await key('Enter');
        await wait(1500); // Wait for Notepad to load
        
        await screenshot('notepad_opened');
        
        // Type a message
        const message = `Hello from Abraham CUA Direct Link!\n\nTimestamp: ${new Date().toISOString()}\nRecipe: notepad_demo.js\n\nThis demonstrates Abraham's ability to control your laptop remotely through browser automation.`;
        
        log('Typing message in Notepad');
        await type(message);
        await wait(500);
        
        await screenshot('message_typed');
        
        // Optional: Save the file
        log('Saving file (Ctrl+S)');
        await key('Control+s');
        await wait(500);
        
        // Type filename
        await type('abraham_demo.txt');
        await wait(300);
        await screenshot('save_dialog');
        
        // Save
        await key('Enter');
        await wait(500);
        
        await screenshot('file_saved');
        
        log('Notepad demo completed successfully');
        
        return {
            success: true,
            message: 'Notepad demo executed successfully',
            file_created: 'abraham_demo.txt',
            message_length: message.length
        };
        
    } catch (error) {
        log(`Recipe failed: ${error.message}`, 'ERROR');
        await screenshot('error_state');
        throw error;
    }
};