package com.iflytek.astron.console.toolkit.service.repo;

import cn.hutool.core.thread.ThreadFactoryBuilder;
import com.alibaba.fastjson2.*;
import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;
import com.baomidou.mybatisplus.core.toolkit.Wrappers;
import com.iflytek.astron.console.commons.constant.ResponseEnum;
import com.iflytek.astron.console.commons.exception.BusinessException;
import com.iflytek.astron.console.toolkit.common.constant.ProjectContent;
import com.iflytek.astron.console.toolkit.config.properties.ApiUrl;
import com.iflytek.astron.console.toolkit.entity.core.knowledge.*;
import com.iflytek.astron.console.toolkit.entity.mongo.Knowledge;
import com.iflytek.astron.console.toolkit.entity.mongo.PreviewKnowledge;
import com.iflytek.astron.console.toolkit.entity.table.knowledge.MysqlKnowledge;
import com.iflytek.astron.console.toolkit.entity.table.knowledge.MysqlPreviewKnowledge;
import java.util.stream.Collectors;
import com.iflytek.astron.console.toolkit.mapper.knowledge.KnowledgeMapper;
import com.iflytek.astron.console.toolkit.mapper.knowledge.PreviewKnowledgeMapper;
import com.iflytek.astron.console.toolkit.entity.pojo.SliceConfig;
import com.iflytek.astron.console.toolkit.entity.table.repo.*;
import com.iflytek.astron.console.toolkit.entity.vo.repo.KnowledgeVO;
import com.iflytek.astron.console.toolkit.handler.KnowledgeV2ServiceCallHandler;
import com.iflytek.astron.console.toolkit.mapper.repo.FileInfoV2Mapper;
import com.iflytek.astron.console.toolkit.service.task.ExtractKnowledgeTaskService;
import com.iflytek.astron.console.toolkit.tool.DataPermissionCheckTool;
import com.iflytek.astron.console.toolkit.util.S3Util;
import jakarta.annotation.Resource;
import lombok.extern.slf4j.Slf4j;
import org.apache.commons.lang3.StringUtils;
import org.springframework.beans.BeanUtils;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.context.annotation.Lazy;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.retry.annotation.Backoff;
import org.springframework.retry.annotation.Retryable;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.CollectionUtils;
import org.springframework.web.client.RestTemplate;
import org.springframework.web.multipart.MultipartFile;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.sql.Timestamp;
import java.time.LocalDateTime;
import java.util.*;
import java.util.concurrent.*;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Collectors;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
import static org.junit.jupiter.api.Assertions.*;
import org.junit.jupiter.api.Test;
import static org.mockito.Mockito.mock; import static org.mockito.Mockito.*;
import static org.mockito.Mockito.*;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
import org.junit.jupiter.api.Test;
import com.alibaba.fastjson2.JSONArray;
import static org.junit.jupiter.api.Assertions.*;
import org.junit.jupiter.api.Test;
import static org.mockito.Mockito.*;
import static org.mockito.Mockito.*;
import static org.junit.jupiter.api.Assertions.*;
import org.junit.jupiter.api.Test;

public class KnowledgeServiceTest {


    @Test
    public void testDeleteKnowledgeWhenNotFound_8042011() {
        String knowledgeId = "non-existent-id";
        assertThrows(BusinessException.class, () -> {
            knowledgeService.deleteKnowledge(knowledgeId);
        });
    }


    @Test
    public void testDeleteKnowledgeSuccess_7235052() {
        // Setup mock data
        MysqlKnowledge mockKnowledge = new MysqlKnowledge();
        mockKnowledge.setId("valid-id");
        mockKnowledge.setFileId("file-id");
        
        // Mock repository behavior
        when(knowledgeMapper.selectById(anyString())).thenReturn(mockKnowledge);
        doNothing().when(knowledgeMapper).deleteById(anyString());
        
        // Call the method
        knowledgeService.deleteKnowledge("valid-id");
        
        // Verify interactions
        verify(knowledgeMapper).selectById("valid-id");
        verify(knowledgeMapper).deleteById("valid-id");
    }


    @Test
    public void testDeleteKnowledgeDocEmptyArray_3223088() {
        JSONArray deleteDocIds = new JSONArray();
        Map<String, List<String>> chunkIdsMap = new HashMap<>();
        
        // Call the method - should not throw any exception
        assertDoesNotThrow(() -> {
            knowledgeService.deleteKnowledgeDoc(deleteDocIds, chunkIdsMap);
        });
    }


    @Test
    public void testDeleteKnowledgeChunksEmptyArray_3765106() {
        String docId = "test-doc-id";
        JSONArray deleteChunkIds = new JSONArray();
        
        // Call the method - should not throw any exception
        assertDoesNotThrow(() -> {
            knowledgeService.deleteKnowledgeChunks(docId, deleteChunkIds);
        });
    }


    @Test
    public void testDeleteKnowledgeWhenNotFound_6096953() {
        String knowledgeId = "non-existent-id";
        assertThrows(BusinessException.class, () -> {
            knowledgeService.deleteKnowledge(knowledgeId);
        });
    }


    @Test
    public void testDeleteKnowledgeSuccess_1089841() {
        // Setup mock data
        MysqlKnowledge mockKnowledge = new MysqlKnowledge();
        mockKnowledge.setId("valid-id");
        mockKnowledge.setFileId("file-id");
        
        // Mock repository behavior
        when(knowledgeMapper.selectById(anyString())).thenReturn(mockKnowledge);
        doNothing().when(knowledgeMapper).deleteById(anyString());
        
        // Call the method
        knowledgeService.deleteKnowledge("valid-id");
        
        // Verify interactions
        verify(knowledgeMapper).selectById("valid-id");
        verify(knowledgeMapper).deleteById("valid-id");
    }


    @Test
    public void testDeleteKnowledgeDocEmptyArray_7767108() {
        JSONArray deleteDocIds = new JSONArray();
        Map<String, List<String>> chunkIdsMap = new HashMap<>();
        
        // Call the method - should not throw any exception
        assertDoesNotThrow(() -> {
            knowledgeService.deleteKnowledgeDoc(deleteDocIds, chunkIdsMap);
        });
    }


    @Test
    public void testDeleteKnowledgeChunksEmptyArray_6245338() {
        String docId = "test-doc-id";
        JSONArray deleteChunkIds = new JSONArray();
        
        // Call the method - should not throw any exception
        assertDoesNotThrow(() -> {
            knowledgeService.deleteKnowledgeChunks(docId, deleteChunkIds);
        });
    }


    @Test
    public void testAddKnowledge4AIUISuccess_8369126() {
        // Setup mock data
        JSONArray addChunkArray = new JSONArray();
        JSONObject chunk = new JSONObject();
        chunk.put("chunkId", "chunk1");
        addChunkArray.add(chunk);
        
        KnowledgeResponse response = new KnowledgeResponse();
        response.setCode(0);
        JSONObject data = new JSONObject();
        data.put("failedChunk", new JSONObject());
        response.setData(data);
        
        // Mock repository behavior
        when(knowledgeV2ServiceCallHandler.saveChunk(any(KnowledgeRequest.class))).thenReturn(response);
        
        // Call the method
        List<String> result = knowledgeService.addKnowledge4AIUI("doc1", "group1", addChunkArray, "AIUI");
        
        // Verify interactions
        verify(knowledgeV2ServiceCallHandler).saveChunk(any(KnowledgeRequest.class));
        assertNotNull(result);
        assertTrue(result.isEmpty());
    }


    @Test
    public void testAddKnowledge4CBGSuccess_4936682() {
        // Setup mock data
        JSONArray addChunkArray = new JSONArray();
        JSONObject chunk = new JSONObject();
        chunk.put("chunkId", "chunk1");
        addChunkArray.add(chunk);
        
        KnowledgeResponse response = new KnowledgeResponse();
        response.setCode(0);
        
        CbgKnowledgeData cbgData = new CbgKnowledgeData();
        cbgData.setDataIndex("data1");
        cbgData.setId("id1");
        
        JSONArray dataArray = new JSONArray();
        dataArray.add(cbgData);
        response.setData(dataArray);
        
        // Mock repository behavior
        when(knowledgeV2ServiceCallHandler.saveChunk(any(KnowledgeRequest.class))).thenReturn(response);
        
        // Call the method
        Map<String, String> result = knowledgeService.addKnowledge4CBG("doc1", "group1", addChunkArray, "CBG");
        
        // Verify interactions
        verify(knowledgeV2ServiceCallHandler).saveChunk(any(KnowledgeRequest.class));
        assertNotNull(result);
        assertFalse(result.isEmpty());
        assertEquals("id1", result.get("data1"));
    }


    @Test
    public void testAddKnowledge4CBGFailure_446839() {
        // Setup mock data
        JSONArray addChunkArray = new JSONArray();
        JSONObject chunk = new JSONObject();
        chunk.put("chunkId", "chunk1");
        addChunkArray.add(chunk);
        
        KnowledgeResponse response = new KnowledgeResponse();
        response.setCode(1); // Failure code
        response.setMessage("Failed to add knowledge");
        
        // Mock repository behavior
        when(knowledgeV2ServiceCallHandler.saveChunk(any(KnowledgeRequest.class))).thenReturn(response);
        
        // Call the method
        Map<String, String> result = knowledgeService.addKnowledge4CBG("doc1", "group1", addChunkArray, "CBG");
        
        // Verify interactions
        verify(knowledgeV2ServiceCallHandler).saveChunk(any(KnowledgeRequest.class));
        assertNotNull(result);
        assertTrue(result.isEmpty());
    }


    @Test
    public void testAddKnowledge4AIUIFailure_470245() {
        // Setup mock data
        JSONArray addChunkArray = new JSONArray();
        JSONObject chunk = new JSONObject();
        chunk.put("chunkId", "chunk1");
        addChunkArray.add(chunk);
        
        KnowledgeResponse response = new KnowledgeResponse();
        response.setCode(1); // Failure code
        response.setMessage("Failed to add knowledge");
        
        // Mock repository behavior
        when(knowledgeV2ServiceCallHandler.saveChunk(any(KnowledgeRequest.class))).thenReturn(response);
        
        // Call the method
        List<String> result = knowledgeService.addKnowledge4AIUI("doc1", "group1", addChunkArray, "AIUI");
        
        // Verify interactions
        verify(knowledgeV2ServiceCallHandler).saveChunk(any(KnowledgeRequest.class));
        assertNotNull(result);
        assertTrue(result.isEmpty());
    }


    @Test
    public void testAddKnowledge4AIUIEmptyArray_1126093() {
        // Setup mock data
        JSONArray addChunkArray = new JSONArray();
        
        // Call the method
        List<String> result = knowledgeService.addKnowledge4AIUI("doc1", "group1", addChunkArray, "AIUI");
        
        // Verify interactions
        assertTrue(result.isEmpty());
    }


    @Test
    public void testAddKnowledge4CBGEmptyArray_422012() {
        // Setup mock data
        JSONArray addChunkArray = new JSONArray();
        
        // Call the method
        Map<String, String> result = knowledgeService.addKnowledge4CBG("doc1", "group1", addChunkArray, "CBG");
        
        // Verify interactions
        assertNotNull(result);
        assertTrue(result.isEmpty());
    }

    @Test
    void testPlaceHolder() {
        assertTrue(true);
    }
}
