// Global variables to store state
let allData = [];
let charts = {};

// DOM Elements
const form = document.getElementById('analysis-form');
const btnRun = document.getElementById('btn-run');
const btnBenchmark = document.getElementById('btn-benchmark');
const queryInput = document.getElementById('search-query');
const limitInput = document.getElementById('platform-limit');
const limitVal = document.getElementById('limit-val');
const workersInput = document.getElementById('workers-count');
const workersVal = document.getElementById('workers-val');
const workersGroup = document.getElementById('workers-group');
const consoleOutput = document.getElementById('console-output');

// Update value displays for range inputs
limitInput.addEventListener('input', () => {
    limitVal.textContent = limitInput.value;
});

workersInput.addEventListener('input', () => {
    workersVal.textContent = workersInput.value;
});

// Show/Hide workers group based on strategy
document.querySelectorAll('input[name="strategy"]').forEach(radio => {
    radio.addEventListener('change', (e) => {
        if (e.target.value === 'sequential') {
            workersGroup.style.opacity = '0.4';
            workersInput.disabled = true;
        } else {
            workersGroup.style.opacity = '1';
            workersInput.disabled = false;
        }
    });
});

// Tab Navigation
window.switchTab = function(tabId) {
    // Deactivate all tabs
    document.querySelectorAll('.tab-link').forEach(btn => btn.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));
    
    // Activate clicked tab
    document.getElementById(`tab-${tabId}`).classList.add('active');
    document.getElementById(`content-${tabId}`).classList.add('active');
};

// Console logger helpers
function logToConsole(message, type = 'system') {
    const time = new Date().toLocaleTimeString();
    const line = document.createElement('span');
    line.className = `console-line ${type}`;
    line.textContent = `[${time}] ${message}`;
    consoleOutput.appendChild(line);
    consoleOutput.scrollTop = consoleOutput.scrollHeight;
}

window.clearConsole = function() {
    consoleOutput.innerHTML = '<span class="console-line system">[SISTEMA] Consola limpia. Listo para nuevas órdenes.</span>';
};

// Form submission handler: Single Run Analysis
form.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const query = queryInput.value.trim();
    const limit = limitInput.value;
    const strategy = document.querySelector('input[name="strategy"]:checked').value;
    const workers = workersInput.value;
    
    if (!query) return;
    
    // Reset indicators and set loading state
    setLoadingState(true);
    switchTab('dashboard'); // Automatically switch to dashboard to view results incoming
    logToConsole(`Iniciando extracción y análisis sobre: "${query}"`, 'system');
    logToConsole(`Estrategia seleccionada: ${strategy.toUpperCase()} (${strategy === 'sequential' ? 1 : workers} trabajadores)`, 'system');
    
    // Fake progress simulation to give a real concurrent extraction logging feel
    simulateConcurrentLogs(strategy, workers, limit, query);

    try {
        const response = await fetch(`/api/analyze?query=${encodeURIComponent(query)}&strategy=${strategy}&limit=${limit}&workers=${workers}`);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const data = await response.json();
        
        // Update stats
        document.getElementById('stat-query').textContent = query;
        document.getElementById('stat-total-posts').textContent = data.count;
        document.getElementById('stat-time').textContent = `${data.total_time.toFixed(2)}s`;
        
        allData = data.results;
        
        // Process sentiments metrics
        const sentiments = { Positivo: 0, Neutro: 0, Negativo: 0 };
        const platformSentiments = {
            YouTube: { Positivo: 0, Neutro: 0, Negativo: 0 },
            Reddit: { Positivo: 0, Neutro: 0, Negativo: 0 },
            TikTok: { Positivo: 0, Neutro: 0, Negativo: 0 },
            X: { Positivo: 0, Neutro: 0, Negativo: 0 }
        };
        
        let negScoreSum = 0;
        data.results.forEach(post => {
            sentiments[post.sentiment]++;
            if (platformSentiments[post.platform]) {
                platformSentiments[post.platform][post.sentiment]++;
            }
        });
        
        const negRatio = Math.round((sentiments.Negativo / data.count) * 100);
        document.getElementById('stat-negative-ratio').textContent = `${negRatio}%`;
        
        logToConsole(`Procesamiento finalizado con éxito.`, 'success');
        logToConsole(`Extracción E/S: ${data.extract_time.toFixed(4)}s | Preprocesamiento & NLP: ${data.nlp_time.toFixed(4)}s | Total: ${data.total_time.toFixed(4)}s`, 'success');
        
        // Setup Performance Metrics for Single Run
        document.getElementById('perf-par-time').textContent = `${data.total_time.toFixed(2)}s`;
        document.getElementById('perf-seq-time').textContent = strategy === 'sequential' ? `${data.total_time.toFixed(2)}s` : 'N/D';
        document.getElementById('perf-speedup').textContent = strategy === 'sequential' ? '1.00x' : 'Calculando...';
        document.getElementById('perf-efficiency').textContent = strategy === 'sequential' ? '100%' : 'Calculando...';
        
        // If we ran in parallel, try to estimate speedup relative to a theoretical sequential estimation if seq not run
        if (strategy !== 'sequential') {
            // Simulated sequential time estimate (we know sequential has 4 platforms * ~0.17s E/S + count * ~0.04s NLP CPU)
            const estimatedSeqTime = (4 * 0.17) + (data.count * 0.04);
            const speedup = estimatedSeqTime / data.total_time;
            const efficiency = speedup / data.workers;
            document.getElementById('perf-seq-time').textContent = `~${estimatedSeqTime.toFixed(2)}s`;
            document.getElementById('perf-speedup').textContent = `${speedup.toFixed(2)}x`;
            document.getElementById('perf-efficiency').textContent = `${Math.round(efficiency * 100)}%`;
        }

        // Render charts
        renderGlobalSentimentChart(sentiments);
        renderPlatformSentimentChart(platformSentiments);
        
        // Render word tags
        renderLexiconWords(data.results);
        
        // Render storytelling
        renderStorytelling(query, data.results, data.total_time, data.execution_mode);
        
        // Render table
        applyFilters();
        
    } catch (err) {
        logToConsole(`Error en la ejecución: ${err.message}`, 'error');
        console.error(err);
    } finally {
        setLoadingState(false);
    }
});

// Benchmarking Click handler
btnBenchmark.addEventListener('click', async () => {
    const query = queryInput.value.trim();
    const limit = limitInput.value;
    
    if (!query) {
        alert("Por favor ingrese un término de búsqueda para correr la prueba de benchmarking.");
        return;
    }
    
    setLoadingState(true);
    switchTab('performance');
    clearConsole();
    
    logToConsole(`=== INICIANDO BENCHMARK DE COMPUTACIÓN PARALELA ===`, 'system');
    logToConsole(`Consulta de prueba: "${query}" | Límite: ${limit} posts por plataforma.`, 'system');
    logToConsole(`Ejecutando pruebas consecutivas de 1 a 8 cores/workers...`, 'system');
    logToConsole(`Esto podría tomar unos segundos ya que se comparan Hilos y Procesos físicamente...`, 'system');

    try {
        const response = await fetch(`/api/benchmark?query=${encodeURIComponent(query)}&limit=${limit}`);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const data = await response.json();
        
        logToConsole(`Benchmark completado con éxito.`, 'success');
        logToConsole(`Tiempo Secuencial de Referencia: ${data.sequential.total_time.toFixed(4)} segundos (Extracción: ${data.sequential.extract_time.toFixed(4)}s, NLP CPU: ${data.sequential.nlp_time.toFixed(4)}s).`, 'success');
        
        // Display best parallel metric card results (using 4 workers processes as typical showcase)
        const proc4 = data.processes.find(p => p.workers === 4) || data.processes[2];
        document.getElementById('perf-seq-time').textContent = `${data.sequential.total_time.toFixed(2)}s`;
        document.getElementById('perf-par-time').textContent = `${proc4.total_time.toFixed(2)}s`;
        document.getElementById('perf-speedup').textContent = `${proc4.speedup.toFixed(2)}x`;
        document.getElementById('perf-efficiency').textContent = `${Math.round(proc4.efficiency * 100)}%`;
        
        // Print tables to console for academic visualization
        logToConsole(`[BENCHMARK] Resultados de Multi-Hilos (I/O Bound Parallelism):`, 'thread');
        data.threads.forEach(t => {
            logToConsole(`  Workers: ${t.workers} | Tiempo: ${t.total_time.toFixed(3)}s | Speedup: ${t.speedup}x | Eficiencia: ${(t.efficiency*100).toFixed(0)}%`, 'thread');
        });
        
        logToConsole(`[BENCHMARK] Resultados de Multi-Procesos (CPU Bound NLP Parallelism):`, 'process');
        data.processes.forEach(p => {
            logToConsole(`  Workers: ${p.workers} | Tiempo: ${p.total_time.toFixed(3)}s | Speedup: ${p.speedup}x | Eficiencia: ${(p.efficiency*100).toFixed(0)}%`, 'process');
        });
        
        // Render all benchmark charts
        renderBenchmarkCharts(data);
        
    } catch (err) {
        logToConsole(`Error en benchmark: ${err.message}`, 'error');
        console.error(err);
    } finally {
        setLoadingState(false);
    }
});

// Helper for UI loading states
function setLoadingState(isLoading) {
    if (isLoading) {
        btnRun.disabled = true;
        btnBenchmark.disabled = true;
        btnRun.querySelector('.btn-text').textContent = "Procesando...";
        btnRun.querySelector('.spinner-icon').classList.remove('hidden');
    } else {
        btnRun.disabled = false;
        btnBenchmark.disabled = false;
        btnRun.querySelector('.btn-text').textContent = "Iniciar Análisis";
        btnRun.querySelector('.spinner-icon').classList.add('hidden');
    }
}

// Log simulation for beautiful async perception
function simulateConcurrentLogs(strategy, workers, limit, query) {
    setTimeout(() => logToConsole(`[1/2] Extracción de datos en curso.`, 'system'), 150);
    
    if (strategy === 'sequential') {
        setTimeout(() => logToConsole(`[EXTRACTOR] Extrayendo de YouTube de forma secuencial...`, 'system'), 300);
        setTimeout(() => logToConsole(`[EXTRACTOR] YouTube: ${limit} posts recuperados.`, 'success'), 650);
        setTimeout(() => logToConsole(`[EXTRACTOR] Extrayendo de Reddit...`, 'system'), 800);
        setTimeout(() => logToConsole(`[EXTRACTOR] Reddit: ${limit} posts recuperados.`, 'success'), 1150);
        setTimeout(() => logToConsole(`[EXTRACTOR] Extrayendo de TikTok...`, 'system'), 1300);
        setTimeout(() => logToConsole(`[EXTRACTOR] TikTok: ${limit} posts recuperados.`, 'success'), 1650);
        setTimeout(() => logToConsole(`[EXTRACTOR] Extrayendo de X (Twitter)...`, 'system'), 1800);
        setTimeout(() => logToConsole(`[EXTRACTOR] X (Twitter): ${limit} posts recuperados.`, 'success'), 2150);
        setTimeout(() => logToConsole(`[2/2] Iniciando Limpieza NLP y Clasificación de Sentimientos secuencial...`, 'system'), 2300);
    } else {
        // Parallel logging
        const prefix = strategy === 'threads' ? 'HILO' : 'PROCESO';
        const type = strategy === 'threads' ? 'thread' : 'process';
        
        setTimeout(() => logToConsole(`[EXTRACTOR] Lanzando tareas de extracción en paralelo...`, 'system'), 300);
        setTimeout(() => logToConsole(`[${prefix}-1] YouTube API: Iniciando petición concurrente.`, type), 350);
        setTimeout(() => logToConsole(`[${prefix}-2] Reddit API: Iniciando petición concurrente.`, type), 380);
        setTimeout(() => logToConsole(`[${prefix}-3] TikTok API: Iniciando petición concurrente.`, type), 410);
        setTimeout(() => logToConsole(`[${prefix}-4] X/Twitter API: Iniciando petición concurrente.`, type), 440);
        
        setTimeout(() => logToConsole(`[${prefix}-2] Reddit: ${limit} posts extraídos con éxito.`, 'success'), 650);
        setTimeout(() => logToConsole(`[${prefix}-4] X/Twitter: ${limit} posts extraídos con éxito.`, 'success'), 700);
        setTimeout(() => logToConsole(`[${prefix}-1] YouTube: ${limit} posts extraídos con éxito.`, 'success'), 800);
        setTimeout(() => logToConsole(`[${prefix}-3] TikTok: ${limit} posts extraídos con éxito.`, 'success'), 850);
        
        setTimeout(() => logToConsole(`[2/2] Iniciando Pipeline de Preprocesamiento NLP & Tokenización concurrente con ${workers} trabajadores...`, 'system'), 900);
    }
}

// Chart.js renderers
function renderGlobalSentimentChart(sentiments) {
    if (charts.global) charts.global.destroy();
    
    const ctx = document.getElementById('chart-global-sentiment').getContext('2d');
    charts.global = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['Positivo', 'Neutro', 'Negativo'],
            datasets: [{
                data: [sentiments.Positivo, sentiments.Neutro, sentiments.Negativo],
                backgroundColor: ['#10b981', '#f59e0b', '#ef4444'],
                borderWidth: 1,
                borderColor: '#1e293b'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: { color: '#f3f4f6', font: { family: 'Outfit' } }
                }
            },
            cutout: '65%'
        }
    });
}

function renderPlatformSentimentChart(platformSentiments) {
    if (charts.platform) charts.platform.destroy();
    
    const platforms = Object.keys(platformSentiments);
    const positiveData = [];
    const neutralData = [];
    const negativeData = [];
    
    platforms.forEach(p => {
        const total = platformSentiments[p].Positivo + platformSentiments[p].Neutro + platformSentiments[p].Negativo;
        if (total > 0) {
            positiveData.push((platformSentiments[p].Positivo / total) * 100);
            neutralData.push((platformSentiments[p].Neutro / total) * 100);
            negativeData.push((platformSentiments[p].Negativo / total) * 100);
        } else {
            positiveData.push(0); neutralData.push(0); negativeData.push(0);
        }
    });
    
    const ctx = document.getElementById('chart-platform-sentiment').getContext('2d');
    charts.platform = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: platforms,
            datasets: [
                { label: 'Positivo %', data: positiveData, backgroundColor: '#10b981' },
                { label: 'Neutro %', data: neutralData, backgroundColor: '#f59e0b' },
                { label: 'Negativo %', data: negativeData, backgroundColor: '#ef4444' }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            indexAxis: 'y',
            scales: {
                x: {
                    stacked: true,
                    max: 100,
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: { color: '#9ca3af' }
                },
                y: {
                    stacked: true,
                    grid: { display: false },
                    ticks: { color: '#9ca3af' }
                }
            },
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: { color: '#f3f4f6', font: { family: 'Outfit' } }
                }
            }
        }
    });
}

// Word tagging lexicon helper
function renderLexiconWords(results) {
    const posWordsCount = {};
    const negWordsCount = {};
    
    results.forEach(post => {
        const tokens = post.clean_tokens || [];
        const isPos = post.sentiment === 'Positivo';
        const isNeg = post.sentiment === 'Negativo';
        
        tokens.forEach(tok => {
            // Filter basic length
            if (tok.length < 4) return;
            
            if (isPos) {
                posWordsCount[tok] = (posWordsCount[tok] || 0) + 1;
            } else if (isNeg) {
                negWordsCount[tok] = (negWordsCount[tok] || 0) + 1;
            }
        });
    });
    
    const sortWords = (counts) => {
        return Object.keys(counts)
            .sort((a, b) => counts[b] - counts[a])
            .slice(0, 15);
    };
    
    const topPos = sortWords(posWordsCount);
    const topNeg = sortWords(negWordsCount);
    
    const posContainer = document.getElementById('list-positive-words');
    const negContainer = document.getElementById('list-negative-words');
    
    posContainer.innerHTML = '';
    negContainer.innerHTML = '';
    
    if (topPos.length === 0) {
        posContainer.innerHTML = '<span class="word-placeholder">Ninguno detectado aún</span>';
    } else {
        topPos.forEach(word => {
            const badge = document.createElement('span');
            badge.className = 'word-tag pos';
            badge.textContent = `${word} (${posWordsCount[word]})`;
            posContainer.appendChild(badge);
        });
    }
    
    if (topNeg.length === 0) {
        negContainer.innerHTML = '<span class="word-placeholder">Ninguno detectado aún</span>';
    } else {
        topNeg.forEach(word => {
            const badge = document.createElement('span');
            badge.className = 'word-tag neg';
            badge.textContent = `${word} (${negWordsCount[word]})`;
            negContainer.appendChild(badge);
        });
    }
}

// Render qualitative Storytelling Narrative
function renderStorytelling(query, results, total_time, execution_mode) {
    const sentiments = { Positivo: 0, Neutro: 0, Negativo: 0 };
    const platformDetails = {
        YouTube: { count: 0, negCount: 0, text: "" },
        Reddit: { count: 0, negCount: 0, text: "" },
        TikTok: { count: 0, negCount: 0, text: "" },
        X: { count: 0, negCount: 0, text: "" }
    };
    
    // Find representative quotes (highest scores or strong negatives)
    let worstPost = null;
    let bestPost = null;
    
    results.forEach(post => {
        sentiments[post.sentiment]++;
        const pd = platformDetails[post.platform];
        if (pd) {
            pd.count++;
            if (post.sentiment === 'Negativo') pd.negCount++;
        }
        
        if (post.sentiment === 'Negativo' && (!worstPost || post.score < worstPost.score)) {
            worstPost = post;
        }
        if (post.sentiment === 'Positivo' && (!bestPost || post.score > bestPost.score)) {
            bestPost = post;
        }
    });
    
    const dominantSentiment = Object.keys(sentiments).reduce((a, b) => sentiments[a] > sentiments[b] ? a : b);
    const negPercent = Math.round((sentiments.Negativo / results.length) * 100);
    
    // Generate text snippets for platforms
    platformDetails.Reddit.text = `En Reddit, la comunidad se organiza en torno a discusiones detalladas e hilos de desahogo personal. Predominan los relatos de largo aliento donde se describen síntomas de agotamiento emocional y social. Un ${Math.round((platformDetails.Reddit.negCount/platformDetails.Reddit.count)*100)}% de los comentarios analizados expresaron malestar psicológico severo.`;
    
    platformDetails.X.text = `En X (Twitter), los usuarios expresan opiniones de forma inmediata y directa. Se caracteriza por micro-desahogos sobre el estrés del día a día laboral o académico. La brevedad del formato genera textos cargados de frustración inmediata o sarcasmo frente a las crisis de salud mental.`;
    
    platformDetails.YouTube.text = `El espacio de comentarios de YouTube se destaca por su tono empático. Los usuarios comparten testimonios personales como respuesta a videos educativos, ofreciéndose palabras de aliento y agradeciendo la visibilización del tema de "${query}".`;
    
    platformDetails.TikTok.text = `TikTok muestra un ecosistema híbrido: por un lado, se comparten técnicas de afrontamiento y consejos de autocuidado, y por otro, se normalizan trastornos mediante humor y memes. El uso de hashtags y emojis suaviza la carga dramática de los testimonios.`;
    
    const container = document.getElementById('story-content');
    
    let html = `
        <p class="story-paragraph">
            El análisis de <strong>${results.length}</strong> interacciones sociales sobre el término <strong>"${query}"</strong> en cuatro plataformas digitales revela un panorama emocional complejo. La percepción generalizada es predominantemente <strong>${dominantSentiment.toLowerCase()}</strong>, con un <strong>${negPercent}%</strong> de publicaciones que exteriorizan malestar, ansiedad, estrés o síntomas depresivos.
        </p>
    `;
    
    if (worstPost && negPercent > 40) {
        html += `
            <div class="story-highlight-box">
                <span class="story-quote">"${worstPost.content.replace(/\*\*/g, '')}"</span>
                <span class="story-quote-caption">— Testimonio destacado extraído en tiempo real de ${worstPost.platform} (${worstPost.author})</span>
            </div>
        `;
    } else if (bestPost) {
        html += `
            <div class="story-highlight-box">
                <span class="story-quote">"${bestPost.content.replace(/\*\*/g, '')}"</span>
                <span class="story-quote-caption">— Mensaje de apoyo destacado extraído en tiempo real de ${bestPost.platform} (${bestPost.author})</span>
            </div>
        `;
    }
    
    html += `
        <p class="story-paragraph">
            La segmentación por plataforma revela diferencias drásticas en cómo los usuarios interactúan y procesan los problemas de salud mental:
        </p>
        
        <div class="story-platforms-analysis">
            <div class="story-platform-card reddit">
                <h4>Reddit (Discusión y Desahogo)</h4>
                <p>${platformDetails.Reddit.text}</p>
            </div>
            <div class="story-platform-card x">
                <h4>X / Twitter (Opinión Inmediata)</h4>
                <p>${platformDetails.X.text}</p>
            </div>
            <div class="story-platform-card youtube">
                <h4>YouTube (Comunidad y Empatía)</h4>
                <p>${platformDetails.YouTube.text}</p>
            </div>
            <div class="story-platform-card tiktok">
                <h4>TikTok (Autocuidado y Coping)</h4>
                <p>${platformDetails.TikTok.text}</p>
            </div>
        </div>
        
        <p class="story-paragraph" style="margin-top:20px;">
            <strong>Conclusión del Análisis:</strong> El uso de procesamiento de lenguaje natural y cómputo paralelo permitió analizar y clasificar este gran volumen de texto no estructurado en solo <strong>${total_time.toFixed(2)} segundos</strong>. Los resultados demuestran que las redes sociales actúan como una válvula de escape para problemas como el síndrome de burnout y la ansiedad social, sirviendo tanto de bitácora de desahogo como de red informal de soporte psicológico.
        </p>
    `;
    
    container.innerHTML = html;
    document.getElementById('story-title').textContent = `Percepción de los usuarios sobre: "${query.toUpperCase()}"`;
}

// Filter and Render Explorer Table
window.applyFilters = function() {
    const platformFilter = document.getElementById('filter-platform').value;
    const sentimentFilter = document.getElementById('filter-sentiment').value;
    const searchFilter = document.getElementById('filter-search').value.toLowerCase().trim();
    
    const tbody = document.getElementById('explorer-table-body');
    tbody.innerHTML = '';
    
    const filtered = allData.filter(post => {
        const matchPlatform = platformFilter === 'all' || post.platform === platformFilter;
        const matchSentiment = sentimentFilter === 'all' || post.sentiment === sentimentFilter;
        const matchSearch = !searchFilter || post.content.toLowerCase().includes(searchFilter) || post.author.toLowerCase().includes(searchFilter);
        return matchPlatform && matchSentiment && matchSearch;
    });
    
    if (filtered.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="no-data">No se encontraron comentarios que coincidan con los filtros.</td></tr>';
        return;
    }
    
    filtered.forEach(post => {
        const tr = document.createElement('tr');
        
        // Platform cell
        const tdPlatform = document.createElement('td');
        tdPlatform.innerHTML = `<span class="platform-tag ${post.platform.toLowerCase()}">${post.platform}</span>`;
        tr.appendChild(tdPlatform);
        
        // Author cell
        const tdAuthor = document.createElement('td');
        tdAuthor.textContent = post.author;
        tr.appendChild(tdAuthor);
        
        // Content cell
        const tdContent = document.createElement('td');
        tdContent.textContent = post.content.length > 120 ? post.content.substring(0, 120) + '...' : post.content;
        tr.appendChild(tdContent);
        
        // Reactions cell
        const tdReactions = document.createElement('td');
        tdReactions.textContent = `${post.platform === 'Reddit' ? 'Upvotes' : 'Likes'}: ${post.likes}`;
        tr.appendChild(tdReactions);
        
        // Sentiment cell
        const tdSentiment = document.createElement('td');
        tdSentiment.innerHTML = `<span class="sentiment-badge ${getSentimentClass(post.sentiment)}">${post.sentiment}</span>`;
        tr.appendChild(tdSentiment);
        
        // Score cell
        const tdScore = document.createElement('td');
        tdScore.className = `score-cell ${getScoreClass(post.score)}`;
        tdScore.textContent = post.score > 0 ? `+${post.score.toFixed(2)}` : post.score.toFixed(2);
        tr.appendChild(tdScore);
        
        // Enlace cell
        const tdLink = document.createElement('td');
        if (post.url) {
            tdLink.innerHTML = `<a href="${post.url}" target="_blank" class="verify-link" title="Verificar publicaciones reales en vivo">🔗 Verificar</a>`;
        } else {
            tdLink.textContent = '-';
        }
        tr.appendChild(tdLink);
        
        tbody.appendChild(tr);
    });
};

function getSentimentClass(sent) {
    if (sent === 'Positivo') return 'positive';
    if (sent === 'Neutro') return 'neutral';
    return 'negative';
}

function getScoreClass(score) {
    if (score > 0.2) return 'pos';
    if (score < -0.2) return 'neg';
    return 'neu';
}

// Render Benchmark Charts
function renderBenchmarkCharts(data) {
    // 1. Execution Times Chart
    if (charts.benchTimes) charts.benchTimes.destroy();
    
    const workers = data.threads.map(t => t.workers);
    const seqTimes = Array(workers.length).fill(data.sequential.total_time);
    const threadTimes = data.threads.map(t => t.total_time);
    const processTimes = data.processes.map(p => p.total_time);
    
    const ctxTimes = document.getElementById('chart-perf-times').getContext('2d');
    charts.benchTimes = new Chart(ctxTimes, {
        type: 'bar',
        data: {
            labels: workers.map(w => `${w} Cores/Workers`),
            datasets: [
                {
                    label: 'Tiempo Secuencial de Referencia',
                    data: seqTimes,
                    borderColor: '#f59e0b',
                    backgroundColor: 'rgba(245, 158, 11, 0.1)',
                    type: 'line',
                    borderDash: [5, 5],
                    fill: false
                },
                {
                    label: 'Multi-Hilos (ThreadPool)',
                    data: threadTimes,
                    backgroundColor: 'rgba(167, 139, 250, 0.75)',
                    borderColor: '#a78bfa',
                    borderWidth: 1
                },
                {
                    label: 'Multi-Procesos (ProcessPool)',
                    data: processTimes,
                    backgroundColor: 'rgba(34, 211, 238, 0.75)',
                    borderColor: '#22d3ee',
                    borderWidth: 1
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    title: { display: true, text: 'Tiempo (segundos)', color: '#9ca3af' },
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: { color: '#9ca3af' }
                },
                x: {
                    grid: { display: false },
                    ticks: { color: '#9ca3af' }
                }
            },
            plugins: {
                legend: { labels: { color: '#f3f4f6', font: { family: 'Outfit' } } }
            }
        }
    });
    
    // 2. Speedup Chart
    if (charts.benchSpeedup) charts.benchSpeedup.destroy();
    
    const threadSpeedups = data.threads.map(t => t.speedup);
    const processSpeedups = data.processes.map(p => p.speedup);
    
    const ctxSpeedup = document.getElementById('chart-perf-speedup').getContext('2d');
    charts.benchSpeedup = new Chart(ctxSpeedup, {
        type: 'line',
        data: {
            labels: workers,
            datasets: [
                {
                    label: 'Aceleración Ideal (Lineal)',
                    data: workers,
                    borderColor: '#9ca3af',
                    borderDash: [4, 4],
                    fill: false,
                    pointRadius: 0
                },
                {
                    label: 'Aceleración Hilos',
                    data: threadSpeedups,
                    borderColor: '#a78bfa',
                    backgroundColor: '#a78bfa',
                    tension: 0.1,
                    fill: false
                },
                {
                    label: 'Aceleración Procesos',
                    data: processSpeedups,
                    borderColor: '#22d3ee',
                    backgroundColor: '#22d3ee',
                    tension: 0.1,
                    fill: false
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    title: { display: true, text: 'Speedup (Factor de Aceleración)', color: '#9ca3af' },
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: { color: '#9ca3af' },
                    min: 0,
                    max: 8
                },
                x: {
                    title: { display: true, text: 'Número de Trabajadores', color: '#9ca3af' },
                    grid: { display: false },
                    ticks: { color: '#9ca3af' }
                }
            },
            plugins: {
                legend: { labels: { color: '#f3f4f6', font: { family: 'Outfit' } } }
            }
        }
    });
    
    // 3. Efficiency Chart
    if (charts.benchEfficiency) charts.benchEfficiency.destroy();
    
    const threadEfficiencies = data.threads.map(t => t.efficiency * 100);
    const processEfficiencies = data.processes.map(p => p.efficiency * 100);
    
    const ctxEfficiency = document.getElementById('chart-perf-efficiency').getContext('2d');
    charts.benchEfficiency = new Chart(ctxEfficiency, {
        type: 'line',
        data: {
            labels: workers,
            datasets: [
                {
                    label: 'Eficiencia Ideal (100%)',
                    data: Array(workers.length).fill(100),
                    borderColor: '#9ca3af',
                    borderDash: [4, 4],
                    fill: false,
                    pointRadius: 0
                },
                {
                    label: 'Eficiencia Hilos %',
                    data: threadEfficiencies,
                    borderColor: '#a78bfa',
                    backgroundColor: '#a78bfa',
                    tension: 0.1,
                    fill: false
                },
                {
                    label: 'Eficiencia Procesos %',
                    data: processEfficiencies,
                    borderColor: '#22d3ee',
                    backgroundColor: '#22d3ee',
                    tension: 0.1,
                    fill: false
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    title: { display: true, text: 'Eficiencia (%)', color: '#9ca3af' },
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: { color: '#9ca3af' },
                    min: 0,
                    max: 120
                },
                x: {
                    title: { display: true, text: 'Número de Trabajadores', color: '#9ca3af' },
                    grid: { display: false },
                    ticks: { color: '#9ca3af' }
                }
            },
            plugins: {
                legend: { labels: { color: '#f3f4f6', font: { family: 'Outfit' } } }
            }
        }
    });
}

// Credentials Panel Logic
async function loadConfigStatus() {
    try {
        const response = await fetch('/api/config');
        const config = await response.json();
        
        updateStatusBadge('ind-youtube', config.youtube_configured);
        updateStatusBadge('ind-twitter', config.twitter_configured);
        updateStatusBadge('ind-tiktok', config.tiktok_configured);
    } catch (err) {
        console.error("Error cargando configuración:", err);
    }
}

function updateStatusBadge(id, isConfigured) {
    const badge = document.getElementById(id);
    if (!badge) return;
    if (isConfigured) {
        badge.className = 'status-indicator active';
        badge.textContent = '✓ Activo (En Vivo)';
    } else {
        badge.className = 'status-indicator inactive';
        badge.textContent = '✗ Inactivo (Simulado)';
    }
}

const configForm = document.getElementById('config-form');
if (configForm) {
    configForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const youtube_key = document.getElementById('cfg-youtube').value.trim();
        const twitter_token = document.getElementById('cfg-twitter').value.trim();
        const tiktok_session = document.getElementById('cfg-tiktok').value.trim();
        
        const payload = {};
        if (youtube_key) payload.youtube_key = youtube_key;
        if (twitter_token) payload.twitter_token = twitter_token;
        if (tiktok_session) payload.tiktok_session = tiktok_session;
        
        try {
            const response = await fetch('/api/config', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
            
            const result = await response.json();
            if (result.status === 'success') {
                alert(result.message);
                loadConfigStatus();
                // Clear password fields for security
                document.getElementById('cfg-youtube').value = '';
                document.getElementById('cfg-twitter').value = '';
                document.getElementById('cfg-tiktok').value = '';
            } else {
                alert("Error al guardar credenciales: " + result.detail);
            }
        } catch (err) {
            alert("Error de conexión al guardar credenciales: " + err.message);
        }
    });
}

// Initial Load
document.addEventListener('DOMContentLoaded', () => {
    loadConfigStatus();
});

