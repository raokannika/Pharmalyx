import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/app_state.dart';
import '../models/research_models.dart';
import 'package:intl/intl.dart';
import 'investigation_results_screen.dart';

class HistoryScreen extends StatefulWidget {
  const HistoryScreen({super.key});

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      Provider.of<AppState>(context, listen: false).fetchHistory();
    });
  }

  void _openInvestigation(BuildContext context, Map<String, dynamic> item) async {
    final appState = Provider.of<AppState>(context, listen: false);
    PharmalyxQueryResponse? resp = item['response'] as PharmalyxQueryResponse?;

    if (resp == null && item['session_id'] != null) {
      showDialog(
        context: context,
        barrierDismissible: false,
        builder: (_) => const Center(child: CircularProgressIndicator()),
      );
      resp = await appState.openSession(item['session_id']);
      if (context.mounted) Navigator.pop(context);
    }

    if (resp != null && context.mounted) {
      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (context) => const InvestigationResultsScreen(),
          settings: RouteSettings(arguments: resp),
        ),
      );
    } else if (context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Could not load investigation results for this session.')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final appState = Provider.of<AppState>(context);
    final history = appState.history;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Analysis History'),
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh),
            onPressed: () {
              appState.fetchHistory();
            },
          ),
          IconButton(
            icon: const Icon(Icons.delete_sweep),
            onPressed: () {
              appState.clearHistory();
            },
          )
        ],
      ),
      body: appState.isLoadingHistory && history.isEmpty
          ? const Center(child: CircularProgressIndicator())
          : history.isEmpty
              ? const Center(child: Text('No history yet.'))
              : ListView.builder(
                  itemCount: history.length,
                  itemBuilder: (context, index) {
                    final item = history[index];
                    final isError = item['isError'] == true;
                    final date = item['timestamp'] as DateTime? ?? DateTime.now();
                    final formattedDate = DateFormat('MMM d, h:mm a').format(date);
                    final molecule = item['molecule'] ?? item['agent'] ?? 'General';

                    return Card(
                      margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                      child: ListTile(
                        leading: CircleAvatar(
                          backgroundColor: isError ? Colors.red.shade100 : Colors.blue.shade100,
                          child: Icon(
                            isError ? Icons.error_outline : Icons.biotech,
                            color: isError ? Colors.red : Colors.blue.shade800,
                          ),
                        ),
                        title: Text(item['query'] ?? 'Unknown Query', maxLines: 1, overflow: TextOverflow.ellipsis),
                        subtitle: Text('$molecule • $formattedDate'),
                        trailing: const Icon(Icons.arrow_forward_ios, size: 16),
                        onTap: () => _openInvestigation(context, item),
                      ),
                    );
                  },
                ),
    );
  }
}
