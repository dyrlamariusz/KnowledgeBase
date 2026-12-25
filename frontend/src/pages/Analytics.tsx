import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  CircularProgress,
  Paper,
  Tabs,
  Tab,
  SelectChangeEvent,
} from '@mui/material';
import Grid from '@mui/material/Grid';
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
  PieChart,
  Pie,
  Cell,
} from 'recharts';

interface SystemMetrics {
  quality: number;
  performance: number;
  cost: number;
}

interface PolicyMetrics {
  policy: string;
  quality: number;
  performance: number;
  cost: number;
  accuracy: number;
  relevance: number;
  latency: number;
  tokenUsage: number;
}

interface QueryMetrics {
  date: string;
  count: number;
  avgLatency: number;
  avgTokens: number;
  policies: {
    text: number;
    fact: number;
    graph: number;
  };
}

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

function TabPanel(props: TabPanelProps) {
  const { children, value, index, ...other } = props;

  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`analytics-tabpanel-${index}`}
      aria-labelledby={`analytics-tab-${index}`}
      {...other}
    >
      {value === index && (
        <Box sx={{ p: 3 }}>
          {children}
        </Box>
      )}
    </div>
  );
}

const Analytics: React.FC = () => {
  const [loading, setLoading] = useState<boolean>(true);
  const [tabValue, setTabValue] = useState<number>(0);
  const [timeRange, setTimeRange] = useState<string>('7d');
  const [systemMetrics, setSystemMetrics] = useState<SystemMetrics>({ quality: 0, performance: 0, cost: 0 });
  const [policyMetrics, setPolicyMetrics] = useState<PolicyMetrics[]>([]);
  const [queryMetrics, setQueryMetrics] = useState<QueryMetrics[]>([]);

  useEffect(() => {
    // Sample data for the demo
    // (a full implementation would load this from the API)
    setTimeout(() => {
      // Sample system metrics
      setSystemMetrics({
        quality: 87,
        performance: 92,
        cost: 78,
      });

      // Sample RAG policy metrics
      setPolicyMetrics([
        {
          policy: 'TextRAG',
          quality: 82,
          performance: 95,
          cost: 90,
          accuracy: 80,
          relevance: 84,
          latency: 120,
          tokenUsage: 450,
        },
        {
          policy: 'FactRAG',
          quality: 88,
          performance: 87,
          cost: 75,
          accuracy: 89,
          relevance: 87,
          latency: 180,
          tokenUsage: 520,
        },
        {
          policy: 'GraphRAG',
          quality: 91,
          performance: 82,
          cost: 68,
          accuracy: 92,
          relevance: 90,
          latency: 210,
          tokenUsage: 580,
        },
      ]);

      // Sample query metrics
      const demoQueryMetrics: QueryMetrics[] = [];
      const today = new Date();
      
      for (let i = 0; i < 30; i++) {
        const date = new Date(today);
        date.setDate(today.getDate() - i);
        const dateStr = date.toISOString().split('T')[0];
        
        demoQueryMetrics.push({
          date: dateStr,
          count: Math.floor(Math.random() * 50) + 10,
          avgLatency: Math.floor(Math.random() * 200) + 100,
          avgTokens: Math.floor(Math.random() * 300) + 300,
          policies: {
            text: Math.floor(Math.random() * 20) + 5,
            fact: Math.floor(Math.random() * 15) + 5,
            graph: Math.floor(Math.random() * 10) + 5,
          },
        });
      }
      
      setQueryMetrics(demoQueryMetrics.reverse());
      setLoading(false);
    }, 1000);
  }, []);

  const handleTabChange = (event: React.SyntheticEvent, newValue: number) => {
    setTabValue(newValue);
  };

  const handleTimeRangeChange = (event: SelectChangeEvent) => {
    setTimeRange(event.target.value);
    // A full implementation would reload data for the new time range
  };

  const getFilteredQueryMetrics = () => {
    let days = 7;
    switch (timeRange) {
      case '24h': days = 1; break;
      case '7d': days = 7; break;
      case '30d': days = 30; break;
      case '90d': days = 90; break;
      default: days = 7;
    }
    return queryMetrics.slice(-days);
  };

  const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042'];

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="60vh">
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Box>
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h4">Analytics</Typography>
        <FormControl variant="outlined" sx={{ minWidth: 120 }}>
          <InputLabel>Time range</InputLabel>
          <Select
            value={timeRange}
            onChange={handleTimeRangeChange}
            label="Time range"
          >
            <MenuItem value="24h">Last 24h</MenuItem>
            <MenuItem value="7d">Last 7 days</MenuItem>
            <MenuItem value="30d">Last 30 days</MenuItem>
            <MenuItem value="90d">Last 90 days</MenuItem>
          </Select>
        </FormControl>
      </Box>

      <Paper sx={{ width: '100%', mb: 4 }}>
        <Tabs
          value={tabValue}
          onChange={handleTabChange}
          indicatorColor="primary"
          textColor="primary"
          variant="fullWidth"
        >
          <Tab label="Overview" />
          <Tab label="RAG policy comparison" />
          <Tab label="Query trends" />
        </Tabs>

        <TabPanel value={tabValue} index={0}>
          <Grid container spacing={3}>
            <Grid item xs={12} md={4}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>Answer quality</Typography>
                  <Box height={200} display="flex" justifyContent="center" alignItems="center">
                    <Box position="relative" display="inline-flex">
                      <CircularProgress
                        variant="determinate"
                        value={systemMetrics.quality}
                        size={160}
                        thickness={5}
                        sx={{ color: '#4caf50' }}
                      />
                      <Box
                        top={0}
                        left={0}
                        bottom={0}
                        right={0}
                        position="absolute"
                        display="flex"
                        alignItems="center"
                        justifyContent="center"
                      >
                        <Typography variant="h4" component="div" color="textPrimary">
                          {`${systemMetrics.quality}%`}
                        </Typography>
                      </Box>
                    </Box>
                  </Box>
                  <Typography variant="body2" color="textSecondary" align="center" mt={2}>
                    Average quality score of the system's answers
                  </Typography>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12} md={4}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>Performance</Typography>
                  <Box height={200} display="flex" justifyContent="center" alignItems="center">
                    <Box position="relative" display="inline-flex">
                      <CircularProgress
                        variant="determinate"
                        value={systemMetrics.performance}
                        size={160}
                        thickness={5}
                        sx={{ color: '#2196f3' }}
                      />
                      <Box
                        top={0}
                        left={0}
                        bottom={0}
                        right={0}
                        position="absolute"
                        display="flex"
                        alignItems="center"
                        justifyContent="center"
                      >
                        <Typography variant="h4" component="div" color="textPrimary">
                          {`${systemMetrics.performance}%`}
                        </Typography>
                      </Box>
                    </Box>
                  </Box>
                  <Typography variant="body2" color="textSecondary" align="center" mt={2}>
                    Average response time and resource usage
                  </Typography>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12} md={4}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>Cost efficiency</Typography>
                  <Box height={200} display="flex" justifyContent="center" alignItems="center">
                    <Box position="relative" display="inline-flex">
                      <CircularProgress
                        variant="determinate"
                        value={systemMetrics.cost}
                        size={160}
                        thickness={5}
                        sx={{ color: '#ff9800' }}
                      />
                      <Box
                        top={0}
                        left={0}
                        bottom={0}
                        right={0}
                        position="absolute"
                        display="flex"
                        alignItems="center"
                        justifyContent="center"
                      >
                        <Typography variant="h4" component="div" color="textPrimary">
                          {`${systemMetrics.cost}%`}
                        </Typography>
                      </Box>
                    </Box>
                  </Box>
                  <Typography variant="body2" color="textSecondary" align="center" mt={2}>
                    Quality relative to token usage
                  </Typography>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>RAG policy usage</Typography>
                  <Box height={300}>
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={[
                            { name: 'TextRAG', value: getFilteredQueryMetrics().reduce((sum, day) => sum + day.policies.text, 0) },
                            { name: 'FactRAG', value: getFilteredQueryMetrics().reduce((sum, day) => sum + day.policies.fact, 0) },
                            { name: 'GraphRAG', value: getFilteredQueryMetrics().reduce((sum, day) => sum + day.policies.graph, 0) },
                          ]}
                          cx="50%"
                          cy="50%"
                          labelLine={false}
                          label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                          outerRadius={100}
                          fill="#8884d8"
                          dataKey="value"
                        >
                          {[
                            { name: 'TextRAG', value: getFilteredQueryMetrics().reduce((sum, day) => sum + day.policies.text, 0) },
                            { name: 'FactRAG', value: getFilteredQueryMetrics().reduce((sum, day) => sum + day.policies.fact, 0) },
                            { name: 'GraphRAG', value: getFilteredQueryMetrics().reduce((sum, day) => sum + day.policies.graph, 0) },
                          ].map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                          ))}
                        </Pie>
                        <Tooltip />
                        <Legend />
                      </PieChart>
                    </ResponsiveContainer>
                  </Box>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>Query activity</Typography>
                  <Box height={300}>
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart
                        data={getFilteredQueryMetrics()}
                        margin={{ top: 5, right: 30, left: 20, bottom: 5 }}
                      >
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="date" />
                        <YAxis />
                        <Tooltip />
                        <Legend />
                        <Line type="monotone" dataKey="count" stroke="#8884d8" name="Number of queries" />
                      </LineChart>
                    </ResponsiveContainer>
                  </Box>
                </CardContent>
              </Card>
            </Grid>
          </Grid>
        </TabPanel>

        <TabPanel value={tabValue} index={1}>
          <Grid container spacing={3}>
            <Grid item xs={12}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>RAG policy comparison</Typography>
                  <Box height={400}>
                    <ResponsiveContainer width="100%" height="100%">
                      <RadarChart cx="50%" cy="50%" outerRadius="80%" data={policyMetrics}>
                        <PolarGrid />
                        <PolarAngleAxis dataKey="policy" />
                        <PolarRadiusAxis angle={30} domain={[0, 100]} />
                        <Radar name="Quality" dataKey="quality" stroke="#8884d8" fill="#8884d8" fillOpacity={0.6} />
                        <Radar name="Performance" dataKey="performance" stroke="#82ca9d" fill="#82ca9d" fillOpacity={0.6} />
                        <Radar name="Cost efficiency" dataKey="cost" stroke="#ffc658" fill="#ffc658" fillOpacity={0.6} />
                        <Legend />
                      </RadarChart>
                    </ResponsiveContainer>
                  </Box>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12} md={6}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>Accuracy and relevance</Typography>
                  <Box height={300}>
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart
                        data={policyMetrics}
                        margin={{ top: 20, right: 30, left: 20, bottom: 5 }}
                      >
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="policy" />
                        <YAxis domain={[0, 100]} />
                        <Tooltip />
                        <Legend />
                        <Bar dataKey="accuracy" name="Accuracy" fill="#8884d8" />
                        <Bar dataKey="relevance" name="Relevance" fill="#82ca9d" />
                      </BarChart>
                    </ResponsiveContainer>
                  </Box>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12} md={6}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>Latency and token usage</Typography>
                  <Box height={300}>
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart
                        data={policyMetrics}
                        margin={{ top: 20, right: 30, left: 20, bottom: 5 }}
                      >
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="policy" />
                        <YAxis yAxisId="left" orientation="left" stroke="#8884d8" />
                        <YAxis yAxisId="right" orientation="right" stroke="#82ca9d" />
                        <Tooltip />
                        <Legend />
                        <Bar yAxisId="left" dataKey="latency" name="Latency (ms)" fill="#8884d8" />
                        <Bar yAxisId="right" dataKey="tokenUsage" name="Token usage" fill="#82ca9d" />
                      </BarChart>
                    </ResponsiveContainer>
                  </Box>
                </CardContent>
              </Card>
            </Grid>
          </Grid>
        </TabPanel>

        <TabPanel value={tabValue} index={2}>
          <Grid container spacing={3}>
            <Grid item xs={12}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>Query trends over time</Typography>
                  <Box height={400}>
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart
                        data={getFilteredQueryMetrics()}
                        margin={{ top: 5, right: 30, left: 20, bottom: 5 }}
                      >
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="date" />
                        <YAxis />
                        <Tooltip />
                        <Legend />
                        <Line type="monotone" dataKey="count" name="Number of queries" stroke="#8884d8" activeDot={{ r: 8 }} />
                      </LineChart>
                    </ResponsiveContainer>
                  </Box>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>RAG policy usage over time</Typography>
                  <Box height={400}>
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart
                        data={getFilteredQueryMetrics()}
                        margin={{ top: 5, right: 30, left: 20, bottom: 5 }}
                      >
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="date" />
                        <YAxis />
                        <Tooltip />
                        <Legend />
                        <Line type="monotone" dataKey="policies.text" name="TextRAG" stroke="#8884d8" />
                        <Line type="monotone" dataKey="policies.fact" name="FactRAG" stroke="#82ca9d" />
                        <Line type="monotone" dataKey="policies.graph" name="GraphRAG" stroke="#ffc658" />
                      </LineChart>
                    </ResponsiveContainer>
                  </Box>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>Average latency and token usage</Typography>
                  <Box height={400}>
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart
                        data={getFilteredQueryMetrics()}
                        margin={{ top: 5, right: 30, left: 20, bottom: 5 }}
                      >
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="date" />
                        <YAxis yAxisId="left" orientation="left" stroke="#8884d8" />
                        <YAxis yAxisId="right" orientation="right" stroke="#82ca9d" />
                        <Tooltip />
                        <Legend />
                        <Line yAxisId="left" type="monotone" dataKey="avgLatency" name="Average latency (ms)" stroke="#8884d8" />
                        <Line yAxisId="right" type="monotone" dataKey="avgTokens" name="Average token usage" stroke="#82ca9d" />
                      </LineChart>
                    </ResponsiveContainer>
                  </Box>
                </CardContent>
              </Card>
            </Grid>
          </Grid>
        </TabPanel>
      </Paper>
    </Box>
  );
};

export default Analytics;
